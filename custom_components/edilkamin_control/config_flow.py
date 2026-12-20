"""Assistant de configuration Edilkamin Control."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector

from .const import (
    CONF_BAGS_PER_FILL,
    CONF_CHRONO,
    CONF_CLIMATE,
    CONF_FAN2,
    CONF_FIRMWARE_URL,
    CONF_WINDOW_CLOSE_DELAY,
    CONF_WINDOW_OPEN_DELAY,
    CONF_HOLIDAYS,
    CONF_WINDOWS,
    CONF_IGNITION_LOG,
    CONF_IGNITIONS,
    CONF_STOP_LOG,
    CONF_MQTT_TOPIC,
    CONF_OBSERVE,
    CONF_PELLET_ENTRY,
    CONF_PRESENCE,
    CONF_RELAX,
    CONF_SCHEDULE_FORMAT,
    CONF_STANDBY,
    CONF_STATUS,
    ALARM_SUFFIXES,
    DEVICE_SUFFIXES,
    DOMAIN,
)

PRESENCE_DOMAINS = ["alarm_control_panel", "person", "device_tracker", "zone", "group",
                    "input_boolean", "binary_sensor", "switch"]
NONE = "none"


def detect_siblings(hass: HomeAssistant, climate: str) -> dict[str, str]:
    """Entités du firmware sur le même appareil que le thermostat (statut, ventilation 2…)."""
    reg = er.async_get(hass)
    ent = reg.async_get(climate)
    found: dict[str, str] = {}
    if ent is None or ent.device_id is None:
        return found
    siblings = [e.entity_id for e in er.async_entries_for_device(reg, ent.device_id)]
    for key, (domain, suffixes) in DEVICE_SUFFIXES.items():
        for eid in siblings:
            if eid.startswith(domain + ".") and any(eid.endswith(s) for s in suffixes):
                found[key] = eid
                break
    return found


def detect_alarm(hass: HomeAssistant, climate: str | None) -> tuple[str | None, str | None]:
    """Alarme du firmware (binary_sensor) et son libellé (sensor), sur l'appareil du thermostat."""
    reg = er.async_get(hass)
    ent = reg.async_get(climate) if climate else None
    if ent is None or ent.device_id is None:
        return None, None
    siblings = [e.entity_id for e in er.async_entries_for_device(reg, ent.device_id)]
    out = []
    for key in ("alarm", "alarm_label"):
        domain, suffixes = ALARM_SUFFIXES[key]
        out.append(next((e for e in siblings if e.startswith(domain + ".") and any(e.endswith(x) for x in suffixes)), None))
    return out[0], out[1]


def detect_logs(hass: HomeAssistant) -> dict[str, str]:
    """Historique tenu par une automatisation : input_text « …derniers_allumages » et « …derniers_arrets »."""
    found: dict[str, str] = {}
    for st in hass.states.async_all("input_text"):
        eid = st.entity_id
        if CONF_IGNITION_LOG not in found and eid.endswith("allumages") and "poele" in eid:
            found[CONF_IGNITION_LOG] = eid
        elif CONF_STOP_LOG not in found and eid.endswith("arrets") and "poele" in eid:
            found[CONF_STOP_LOG] = eid
    return found


def detect_reservoir_logs(hass: HomeAssistant) -> dict[str, str]:
    """Suivi de réservoir tenu par une automatisation (vue Poêle), trouvé par le nom des entités."""
    wanted = {
        "hours": ("sensor", "heures_depuis_remplissage"),
        "durations": ("input_text", "durees_reservoirs"),
        "load": ("input_number", "dernier_chargement"),
        "threshold": ("input_number", "seuil_alerte_reservoir"),
    }
    found: dict[str, str] = {}
    for key, (domain, suffix) in wanted.items():
        for st in hass.states.async_all(domain):
            if st.entity_id.endswith(suffix) and "poele" in st.entity_id:
                found[key] = st.entity_id
                break
    return found


def guess_topic(hass: HomeAssistant, climate: str) -> str:
    """Sujet du planning de secours d'après l'identifiant MQTT du thermostat (« 322707E4_… »)."""
    ent = er.async_get(hass).async_get(climate)
    if ent and ent.platform == "mqtt" and ent.unique_id and "_" in ent.unique_id:
        return f"edilkamin/{ent.unique_id.split('_')[0]}/schedule"
    return ""


def pellet_entries(hass: HomeAssistant) -> list[selector.SelectOptionDict]:
    return [selector.SelectOptionDict(value=e.entry_id, label=e.title)
            for e in hass.config_entries.async_entries("suivi_stock_pellet")]


def presence_list(value: Any) -> list[str]:
    """Présence : une entité (anciennes versions) ou une liste."""
    if not value:
        return []
    return [e for e in ([value] if isinstance(value, str) else list(value)) if e]


def entities_schema(hass: HomeAssistant, d: dict[str, Any]) -> vol.Schema:
    def ent(domain: str | list[str]) -> selector.EntitySelector:
        return selector.EntitySelector(selector.EntitySelectorConfig(domain=domain))

    def opt(key: str) -> vol.Optional:
        return vol.Optional(key, description={"suggested_value": d.get(key)})

    schema: dict[Any, Any] = {
        vol.Required(CONF_STATUS, default=d.get(CONF_STATUS, vol.UNDEFINED)): ent("sensor"),
        vol.Required(CONF_STANDBY, default=d.get(CONF_STANDBY, vol.UNDEFINED)): ent("switch"),
        opt(CONF_FAN2): ent("select"),
        opt(CONF_RELAX): ent("switch"),
        opt(CONF_CHRONO): ent("switch"),
        opt(CONF_IGNITIONS): ent("sensor"),
        opt(CONF_IGNITION_LOG): ent(["input_text", "text"]),
        opt(CONF_STOP_LOG): ent(["input_text", "text"]),
        vol.Optional(CONF_PRESENCE, description={"suggested_value": presence_list(d.get(CONF_PRESENCE))}):
            selector.EntitySelector(selector.EntitySelectorConfig(domain=PRESENCE_DOMAINS, multiple=True)),
        opt(CONF_MQTT_TOPIC): selector.TextSelector(),
        opt(CONF_FIRMWARE_URL): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.URL)),
        opt(CONF_WINDOWS): selector.EntitySelector(selector.EntitySelectorConfig(
            domain="binary_sensor", device_class=["window", "door", "opening", "garage_door"], multiple=True)),
        vol.Required(CONF_WINDOW_OPEN_DELAY, default=d.get(CONF_WINDOW_OPEN_DELAY, 2)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=60, step=1, unit_of_measurement="min", mode=selector.NumberSelectorMode.SLIDER)),
        vol.Required(CONF_WINDOW_CLOSE_DELAY, default=d.get(CONF_WINDOW_CLOSE_DELAY, 0)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=60, step=1, unit_of_measurement="min", mode=selector.NumberSelectorMode.SLIDER)),
        opt(CONF_HOLIDAYS): ent("calendar"),
        vol.Required(CONF_SCHEDULE_FORMAT, default=d.get(CONF_SCHEDULE_FORMAT, "v2")): selector.SelectSelector(
            selector.SelectSelectorConfig(options=["v2", "v1"], translation_key="schedule_format",
                                          mode=selector.SelectSelectorMode.DROPDOWN)),
    }
    pe = pellet_entries(hass)
    if pe:
        schema[vol.Required(CONF_PELLET_ENTRY, default=d.get(CONF_PELLET_ENTRY) or NONE)] = selector.SelectSelector(
            selector.SelectSelectorConfig(options=[selector.SelectOptionDict(value=NONE, label="—"), *pe],
                                          mode=selector.SelectSelectorMode.DROPDOWN))
        schema[vol.Required(CONF_BAGS_PER_FILL, default=d.get(CONF_BAGS_PER_FILL, 1))] = selector.NumberSelector(
            selector.NumberSelectorConfig(min=0.5, max=10, step=0.5, mode=selector.NumberSelectorMode.BOX))
    schema[vol.Required(CONF_OBSERVE, default=d.get(CONF_OBSERVE, False))] = selector.BooleanSelector()
    return vol.Schema(schema)


def clean(user_input: dict[str, Any]) -> dict[str, Any]:
    out = dict(user_input)
    if out.get(CONF_PELLET_ENTRY) == NONE:
        out[CONF_PELLET_ENTRY] = None
    out[CONF_WINDOWS] = list(out.get(CONF_WINDOWS) or [])
    out[CONF_PRESENCE] = presence_list(out.get(CONF_PRESENCE))
    for k in (CONF_FAN2, CONF_RELAX, CONF_CHRONO, CONF_IGNITIONS, CONF_IGNITION_LOG, CONF_STOP_LOG, CONF_MQTT_TOPIC, CONF_FIRMWARE_URL, CONF_HOLIDAYS):
        out.setdefault(k, None)
        if out[k] == "":
            out[k] = None
    return out


class EdilkaminControlConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Étape 1 : le thermostat du poêle (firmware ESP32)."""
        if user_input is not None:
            climate = user_input[CONF_CLIMATE]
            await self.async_set_unique_id(climate)
            self._abort_if_unique_id_configured()
            self._data = {CONF_CLIMATE: climate}
            return await self.async_step_entities()
        candidates = [s.entity_id for s in self.hass.states.async_all("climate")]
        # Thermostat proposé : celui dont l'appareil porte les entités du firmware (statut et stand-by)
        default = next((c for c in candidates if {CONF_STATUS, CONF_STANDBY} <= detect_siblings(self.hass, c).keys()),
                       next((c for c in candidates if "edilkamin" in c), candidates[0] if len(candidates) == 1 else vol.UNDEFINED))
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_CLIMATE, default=default): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="climate"))}),
        )

    async def async_step_entities(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Étape 2 : entités détectées sur l'appareil, présence, planning de secours, granulés."""
        climate = self._data[CONF_CLIMATE]
        if user_input is not None:
            data = {**self._data, **clean(user_input)}
            state = self.hass.states.get(climate)
            title = (state.attributes.get("friendly_name") if state else None) or "Poêle"
            return self.async_create_entry(title=title, data=data)
        defaults = {**detect_siblings(self.hass, climate), **detect_logs(self.hass),
                    CONF_MQTT_TOPIC: guess_topic(self.hass, climate)}
        pe = pellet_entries(self.hass)
        if pe:
            defaults[CONF_PELLET_ENTRY] = pe[0]["value"]
        return self.async_show_form(step_id="entities", data_schema=entities_schema(self.hass, defaults),
                                    description_placeholders={"climate": climate})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return EdilkaminControlOptionsFlow()


class EdilkaminControlOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Menu : réglages de l'intégration ou WiFi et MQTT de l'ESP32."""
        return self.async_show_menu(step_id="init", menu_options=["settings", "esp_network"])

    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=clean(user_input))
        current = {**self.config_entry.data, **self.config_entry.options}
        for k, v in detect_logs(self.hass).items():
            current[k] = current.get(k) or v
        return self.async_show_form(step_id="settings", data_schema=entities_schema(self.hass, current))

    async def async_step_esp_network(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """WiFi principal, WiFi de secours et serveur MQTT de l'ESP32, envoyés par MQTT et testés par l'ESP32."""
        ctl = getattr(self.config_entry, "runtime_data", None)
        if ctl is None:
            return self.async_abort(reason="esp_unavailable")
        if not ctl.esp_base():
            return self.async_abort(reason="esp_no_topic")
        if not ctl.esp_available() or not ctl.esp_version:
            return self.async_abort(reason="esp_unavailable")
        if not ctl.esp_supports_net():
            return self.async_abort(reason="esp_too_old", description_placeholders={"version": ctl.esp_version})
        diag = ctl.esp_diag
        ha_broker, ha_user = ha_mqtt_broker(self.hass)
        cur = {
            NET_WIFI1_SSID: diag.get("wifi1") or (diag.get("wifi") if not diag.get("wifi_secours") else "") or "",
            NET_WIFI2_SSID: diag.get("wifi2") or "",
            NET_MQTT_SERVER: diag.get("mqtt_server") or ha_broker or "",
            NET_MQTT_PORT: int(diag.get("mqtt_port") or 1883),
            NET_MQTT_USER: ha_user or "",
        }
        errors: dict[str, str] = {}
        values = dict(cur)
        confirm = False
        if user_input is not None:
            values = {**cur, **{k: v for k, v in user_input.items() if not k.endswith("_pass")}}
            payload, err = net_payload(cur, user_input)
            server = str(user_input.get(NET_MQTT_SERVER) or "").strip()
            moved = "mqtt" in payload and server.lower() != str(cur[NET_MQTT_SERVER]).lower() and (
                not ha_broker or server.lower() != ha_broker.lower())
            if err:
                errors["base"] = err
            elif not payload:
                errors["base"] = "nothing_changed"
            elif moved and not user_input.get(NET_CONFIRM_MOVE):
                errors["base"] = "mqtt_server_moved"
                confirm = True
            else:
                await ctl.async_send_net_config(payload)
                return self.async_abort(reason="net_sent")
        return self.async_show_form(
            step_id="esp_network", data_schema=net_schema(values, confirm), errors=errors,
            description_placeholders={"ha_broker": ha_broker or "?", "version": ctl.esp_version or "?"})


# ---------------------------------------------------------------- ESP32 : WiFi et MQTT
NET_WIFI1_SSID, NET_WIFI1_PASS = "wifi1_ssid", "wifi1_pass"
NET_WIFI2_SSID, NET_WIFI2_PASS = "wifi2_ssid", "wifi2_pass"
NET_MQTT_SERVER, NET_MQTT_PORT, NET_MQTT_USER, NET_MQTT_PASS = "mqtt_server", "mqtt_port", "mqtt_user", "mqtt_pass"
NET_CONFIRM_MOVE = "mqtt_confirm_move"


def ha_mqtt_broker(hass: HomeAssistant) -> tuple[str | None, str | None]:
    """Serveur et utilisateur MQTT de Home Assistant (intégration MQTT)."""
    for e in hass.config_entries.async_entries("mqtt"):
        return e.data.get("broker"), e.data.get("username")
    return None, None


def net_schema(v: dict[str, Any], confirm: bool) -> vol.Schema:
    text = selector.TextSelector()
    pwd = selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))
    schema: dict = {
        vol.Required(NET_WIFI1_SSID, default=v.get(NET_WIFI1_SSID) or ""): text,
        vol.Optional(NET_WIFI1_PASS): pwd,
        vol.Optional(NET_WIFI2_SSID, description={"suggested_value": v.get(NET_WIFI2_SSID) or ""}): text,
        vol.Optional(NET_WIFI2_PASS): pwd,
        vol.Required(NET_MQTT_SERVER, default=v.get(NET_MQTT_SERVER) or ""): text,
        vol.Required(NET_MQTT_PORT, default=int(v.get(NET_MQTT_PORT) or 1883)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=1, max=65535, step=1, mode=selector.NumberSelectorMode.BOX)),
        vol.Optional(NET_MQTT_USER, description={"suggested_value": v.get(NET_MQTT_USER) or ""}): text,
        vol.Optional(NET_MQTT_PASS): pwd,
    }
    if confirm:
        schema[vol.Optional(NET_CONFIRM_MOVE, default=False)] = selector.BooleanSelector()
    return vol.Schema(schema)


def net_payload(cur: dict[str, Any], ui: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    """Seuls les réglages modifiés sont envoyés ; un mot de passe laissé vide garde l'actuel."""
    out: dict[str, Any] = {}

    def s(key: str) -> str:
        return str(ui.get(key) or "").strip()

    def wifi_pass_ok(p: str) -> bool:
        return not p or 8 <= len(p) <= 63

    w1, p1 = s(NET_WIFI1_SSID), str(ui.get(NET_WIFI1_PASS) or "")
    w2, p2 = s(NET_WIFI2_SSID), str(ui.get(NET_WIFI2_PASS) or "")
    if not w1 or len(w1.encode()) > 32 or len(w2.encode()) > 32:
        return {}, "wifi_ssid_invalid"
    if not wifi_pass_ok(p1) or not wifi_pass_ok(p2):
        return {}, "wifi_pass_invalid"
    if w2 and w2 == w1:
        return {}, "wifi_same"
    if w2 != (cur.get(NET_WIFI2_SSID) or "") or p2:
        out["wifi2"] = {"ssid": w2, **({"pass": p2} if p2 else {})}
    server, user, mp = s(NET_MQTT_SERVER), s(NET_MQTT_USER), str(ui.get(NET_MQTT_PASS) or "")
    try:
        port = int(float(ui.get(NET_MQTT_PORT) or 1883))
    except (TypeError, ValueError):
        port = 0
    if not server or len(server) > 39 or not 0 < port < 65536 or len(user) > 31 or len(mp) > 31:
        return {}, "mqtt_invalid"
    m: dict[str, Any] = {}
    if server != (cur.get(NET_MQTT_SERVER) or ""):
        m["server"] = server
    if port != int(cur.get(NET_MQTT_PORT) or 1883):
        m["port"] = port
    if user != (cur.get(NET_MQTT_USER) or "") or mp:
        m["user"] = user
    if mp:
        m["pass"] = mp
    if m:
        out["mqtt"] = m
    if w1 != (cur.get(NET_WIFI1_SSID) or "") or p1:
        out["wifi1"] = {"ssid": w1, **({"pass": p1} if p1 else {})}
    return out, None
