"""Time-limited permission to export from the battery."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util
from .sensor import device


async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([ShouldExport(entry)])


class ShouldExport(CoordinatorEntity,BinarySensorEntity):
    _attr_has_entity_name=True
    _attr_name='Should export'
    _attr_icon='mdi:battery-arrow-up-outline'
    _cancel=None

    def __init__(self,entry):
        super().__init__(entry.runtime_data)
        self._attr_unique_id=f'{entry.entry_id}_should_export'
        self._attr_device_info=device(entry)

    @property
    def deadline(self):
        d=self.coordinator.data
        if not (d.get('ready') and d.get('should_export') and d.get('peak_active')):return None
        deadlines=[dt_util.parse_datetime(d.get(key) or '') for key in ('valid_until','export_until')]
        return min(deadlines) if all(deadlines) else None

    @property
    def is_on(self):
        until=self.deadline
        return until is not None and until>dt_util.utcnow()

    @property
    def extra_state_attributes(self):
        return {k:self.coordinator.data.get(k) for k in
                ('export_until','valid_until','import_risk_percent','planned_export_kwh','expected_export_kwh')}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self._clear_timer)
        self._schedule_stop()

    @callback
    def _clear_timer(self):
        if self._cancel:
            self._cancel()
            self._cancel=None

    @callback
    def _schedule_stop(self):
        self._clear_timer()
        if self.is_on:
            self._cancel=async_track_point_in_utc_time(self.hass,self._expire,self.deadline)

    @callback
    def _expire(self,now):
        self._cancel=None
        self.async_write_ha_state()

    @callback
    def _handle_coordinator_update(self):
        self._schedule_stop()
        super()._handle_coordinator_update()
