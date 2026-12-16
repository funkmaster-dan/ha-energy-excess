"""Import risk and AC export energy for the recommended plan."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfEnergy, PERCENTAGE
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.util import dt as dt_util
from .const import DOMAIN


def device(entry):
    return DeviceInfo(identifiers={(DOMAIN,entry.entry_id)},name=entry.title,
                      manufacturer='Home experiment',model='ToU discharge forecast',
                      configuration_url=entry.options.get('url',entry.data['url']))


async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([PlanSensor(entry,'planned_export_kwh','Export cap'),
                        PlanSensor(entry,'expected_export_kwh','Expected export'),
                        PlanSensor(entry,'additional_import_probability','Additional import risk')])


class PlanSensor(CoordinatorEntity,SensorEntity):
    _attr_has_entity_name=True
    _attr_state_class=SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision=2

    def __init__(self,entry,key,label):
        super().__init__(entry.runtime_data)
        self.key=key
        self._attr_unique_id=f'{entry.entry_id}_{key}'
        self._attr_name=label
        self._attr_device_info=device(entry)
        self._attr_native_unit_of_measurement=PERCENTAGE
        if key.endswith('_kwh'):
            self._attr_native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR
            self._attr_device_class=SensorDeviceClass.ENERGY
            self._attr_state_class=None

    @property
    def available(self):
        data=self.coordinator.data
        expiry=dt_util.parse_datetime(data.get('valid_until') or '')
        return super().available and data.get('ready') and expiry is not None and expiry>dt_util.utcnow()

    @property
    def native_value(self):
        value=self.coordinator.data.get(self.key)
        if value is None:return None
        return value if self.key.endswith('_kwh') else 100*value
