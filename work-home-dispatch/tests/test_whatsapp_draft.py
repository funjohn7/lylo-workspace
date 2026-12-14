from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch
from urllib.parse import parse_qs, urlsplit

from work_home import prepare_whatsapp_draft


class WhatsAppDraft(IsolatedAsyncioTestCase):
    async def test_native_handoff_preserves_the_recipient_and_full_message(self):
        message = "Lylo route\nhttps://www.google.com/maps/dir/?api=1&destination=Singapore"
        with patch("work_home.asyncio.create_subprocess_exec",
                   return_value=SimpleNamespace(wait=AsyncMock(return_value=0))) as launch:
            await prepare_whatsapp_draft("+6591234567",message)
        command = launch.await_args.args
        self.assertEqual(command[:3],("/usr/bin/open","-b","net.whatsapp.WhatsApp"))
        url = urlsplit(command[3])
        self.assertEqual((url.scheme,url.netloc),("whatsapp","send"))
        self.assertEqual(parse_qs(url.query),{"phone":["6591234567"],"text":[message]})

    async def test_launch_failure_does_not_fall_back_to_browser(self):
        with patch("work_home.asyncio.create_subprocess_exec",
                   return_value=SimpleNamespace(wait=AsyncMock(return_value=1))) as launch:
            with self.assertRaisesRegex(ValueError,"Could not open WhatsApp"):
                await prepare_whatsapp_draft("+6591234567","Example")
        launch.assert_awaited_once()
