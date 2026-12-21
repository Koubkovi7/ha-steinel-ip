"""Run with python -m unittest discover -s tests in a Home Assistant environment."""
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from custom_components.steinel_ip.config_flow import SteinelFlow
from custom_components.steinel_ip.device import fingerprint, settings


class SetupTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.form = dict(broker="broker.local", username="test", mqtt_password="example",
                         password="example-admin", tls=True)
        self.flow = Mock()
        self.flow.async_set_unique_id = AsyncMock()
        self.device = {"MacAddress": "02:00:00:00:00:01"}
        self.desired = settings(self.form, "020000000001")
        self.empty = dict.fromkeys(self.desired, "")
        self.empty["Enable"] = False

    @patch("custom_components.steinel_ip.config_flow.request", new_callable=AsyncMock)
    async def test_setup(self, api):
        api.side_effect = [self.device, self.empty, {"err": 0},
                           {**self.desired, "Password": "write only"}]
        await SteinelFlow._apply(self.flow, self.form)
        body = api.await_args_list[2].args[-1]
        self.assertTrue(body["HomeAssistant"] and body["PublishOnValueChange"])
        self.assertEqual(body["BrokerPort"], 8883)
        self.assertFalse(body["Insecure"])
        self.assertEqual(self.flow.async_create_entry.call_args.kwargs["data"],
                         {"host": self.flow.host})

    @patch("custom_components.steinel_ip.config_flow.request", new_callable=AsyncMock)
    async def test_existing(self, api):
        api.side_effect = [self.device, {**self.empty, "BrokerHostname": "existing"}]
        await SteinelFlow._apply(self.flow, self.form)
        self.flow.async_abort.assert_called_once_with(reason="existing")
        self.assertEqual(api.await_count, 2)

    @patch("custom_components.steinel_ip.config_flow.request", new_callable=AsyncMock)
    async def test_failed_write(self, api):
        api.side_effect = [self.device, self.empty, {"err": 1}]
        with self.assertRaises(ValueError):
            await SteinelFlow._apply(self.flow, self.form)
        self.flow.async_create_entry.assert_not_called()

    async def test_fingerprint(self):
        import hashlib
        writer = Mock()
        writer.get_extra_info.return_value.getpeercert.return_value = b"abc"
        with patch("asyncio.open_connection", return_value=(None, writer)):
            pin = await fingerprint("sensor.local")
        self.assertEqual(len(pin.split(":")), 32)
        self.assertEqual(pin.replace(":", ""), hashlib.sha256(b"abc").hexdigest())
        writer.close.assert_called_once()
