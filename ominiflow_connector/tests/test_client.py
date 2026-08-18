"""
Unit tests for OminiflowClient
==============================
Tests phone normalization, payload generation, header handling,
mocked API responses, and error recovery.
"""

import unittest
from unittest.mock import patch, MagicMock
from ominiflow_connector.api.client import OminiflowClient


class TestOminiflowClient(unittest.TestCase):

    def setUp(self):
        self.client = OminiflowClient(
            base_url="https://whatsapp.ominiflow.com",
            api_token="test_token_12345",
            company_id="42",
        )

    def test_phone_normalization(self):
        # 10 digit number with default +91
        self.assertEqual(self.client.normalize_phone("9876543210"), "+919876543210")
        # Leading 0 stripped and +91 added
        self.assertEqual(self.client.normalize_phone("09876543210"), "+919876543210")
        # Already has +
        self.assertEqual(self.client.normalize_phone("+919876543210"), "+919876543210")
        # International with spaces and hyphens
        self.assertEqual(self.client.normalize_phone("+1 (555) 234-5678"), "+15552345678")
        # Empty string
        self.assertEqual(self.client.normalize_phone(""), "")

    @patch("requests.get")
    def test_test_connection_success(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "status": "success",
            "templates": [{"id": 1, "name": "order_alert", "language": "en"}],
        }
        mock_get.return_value = mock_resp

        result = self.client.test_connection()
        self.assertTrue(result["success"])
        self.assertEqual(result["templates_count"], 1)

    @patch("requests.get")
    def test_test_connection_auth_failure(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_get.return_value = mock_resp

        result = self.client.test_connection()
        self.assertFalse(result["success"])
        self.assertIn("Authentication failed", result["message"])

    @patch("requests.post")
    def test_send_template_message_json(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "status": "success",
            "message_id": 999,
            "message_wamid": "wamid.HBgL123456",
        }
        mock_post.return_value = mock_resp

        components = [
            {
                "type": "body",
                "parameters": [
                    {"type": "text", "text": "Acme Corp"},
                    {"type": "text", "text": "INV-001"},
                ],
            }
        ]

        result = self.client.send_template_message(
            phone="9876543210",
            template_name="sales_invoice_alert",
            template_language="en",
            components=components,
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["message_id"], 999)
        self.assertEqual(result["message_wamid"], "wamid.HBgL123456")

        # Verify POST payload sent to requests
        called_args, called_kwargs = mock_post.call_args
        self.assertEqual(called_kwargs["json"]["phone"], "+919876543210")
        self.assertEqual(called_kwargs["json"]["template_name"], "sales_invoice_alert")
        self.assertEqual(called_kwargs["json"]["company_id"], "42")
        self.assertEqual(called_kwargs["json"]["components"], components)

    @patch("requests.post")
    def test_send_template_message_multipart_pdf(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "status": "success",
            "message_id": 1001,
            "message_wamid": "wamid.HBgLPDF123",
        }
        mock_post.return_value = mock_resp

        fake_pdf = b"%PDF-1.4 dummy pdf content"
        result = self.client.send_template_message(
            phone="9876543210",
            template_name="invoice_with_pdf",
            template_language="en",
            header_media_bytes=fake_pdf,
            header_filename="INV-001.pdf",
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["message_id"], 1001)

        # Verify multipart files and data in kwargs
        called_args, called_kwargs = mock_post.call_args
        self.assertIn("files", called_kwargs)
        self.assertIn("header_media", called_kwargs["files"])
        self.assertEqual(called_kwargs["data"]["header_filename"], "INV-001.pdf")


if __name__ == "__main__":
    unittest.main()
