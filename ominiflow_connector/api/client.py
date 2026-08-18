"""
OminiFlow REST API Client
=========================
Communicates with the OminiFlow WhatsApp Backend.
Verified against OminiFlow Backend (Modules/Wpbox/Http/Controllers/APIController.php).
"""

import json
import re
import requests
from typing import Dict, Any, Optional, List, Tuple

try:
    import frappe
except ImportError:
    frappe = None


class OminiflowClient:
    """Client for calling verified OminiFlow WhatsApp endpoints."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_token: Optional[str] = None,
        company_id: Optional[str] = None,
        timeout: int = 25,
    ):
        if not base_url or not api_token:
            if frappe:
                settings = frappe.get_single("Ominiflow Settings")
                base_url = base_url or settings.get("base_url")
                # Retrieve password securely via frappe get_password
                if not api_token:
                    try:
                        api_token = settings.get_password("api_token")
                    except Exception:
                        api_token = settings.get("api_token")
                company_id = company_id or settings.get("company_id")

        self.base_url = (base_url or "https://whatsapp.ominiflow.com").rstrip("/")
        self.api_token = (api_token or "").strip()
        self.company_id = str(company_id).strip() if company_id else None
        self.timeout = timeout

    def _get_headers(self, is_multipart: bool = False) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Accept": "application/json",
        }
        if not is_multipart:
            headers["Content-Type"] = "application/json"
        return headers

    @staticmethod
    def normalize_phone(phone: str, default_country_code: str = "+91") -> str:
        """
        Normalize recipient phone numbers to digits / E.164.
        Removes spaces, hyphens, parentheses. Adds country code if missing.
        """
        if not phone:
            return ""
        
        # Remove all whitespace, dashes, parentheses
        cleaned = re.sub(r"[\s\-\(\)]", "", str(phone).strip())
        
        # Strip leading 0s if present
        if cleaned.startswith("0") and len(cleaned) == 11:
            cleaned = cleaned[1:]

        # If already has '+' or standard 12-digit format with country code
        if cleaned.startswith("+"):
            return cleaned
        
        # If default country code is provided and phone does not have country code
        if default_country_code and not cleaned.startswith("+"):
            code = default_country_code if default_country_code.startswith("+") else f"+{default_country_code}"
            # E.g. If 10 digits (typical national number), prepend country code
            if len(cleaned) == 10:
                return f"{code}{cleaned}"
        
        return cleaned

    def test_connection(self) -> Dict[str, Any]:
        """
        Test API connection against OminiFlow getTemplates endpoint.
        Verified: GET /api/wpbox/getTemplates
        """
        if not self.api_token:
            return {
                "success": False,
                "message": "API Token is missing. Please configure your OminiFlow API Token.",
            }

        url = f"{self.base_url}/api/wpbox/getTemplates"
        params = {}
        if self.company_id:
            params["company_id"] = self.company_id

        try:
            response = requests.get(
                url,
                headers=self._get_headers(),
                params=params,
                timeout=self.timeout,
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "success" or "templates" in data:
                    templates = data.get("templates", [])
                    return {
                        "success": True,
                        "message": f"Connection successful! Found {len(templates)} approved WhatsApp template(s).",
                        "templates_count": len(templates),
                        "templates": templates,
                    }
                else:
                    return {
                        "success": False,
                        "message": data.get("message") or "Unexpected response structure from OminiFlow.",
                    }
            elif response.status_code in (401, 403):
                return {
                    "success": False,
                    "message": f"Authentication failed (HTTP {response.status_code}). Please verify your OminiFlow API Token.",
                }
            else:
                return {
                    "success": False,
                    "message": f"Server returned HTTP {response.status_code}: {response.text[:300]}",
                }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "message": f"Connection error: {str(e)}",
            }

    def get_templates(self) -> List[Dict[str, Any]]:
        """
        Fetch approved WhatsApp templates from OminiFlow.
        Verified: GET /api/wpbox/getTemplates
        """
        url = f"{self.base_url}/api/wpbox/getTemplates"
        params = {}
        if self.company_id:
            params["company_id"] = self.company_id

        try:
            response = requests.get(
                url,
                headers=self._get_headers(),
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
            if data.get("status") == "success" or "templates" in data:
                return data.get("templates", [])
            return []
        except Exception as e:
            if frappe:
                frappe.log_error(f"OminiFlow get_templates failed: {str(e)}", "OminiFlow Connector")
            return []

    def send_template_message(
        self,
        phone: str,
        template_name: str,
        template_language: str = "en",
        components: Optional[List[Dict[str, Any]]] = None,
        header_media_bytes: Optional[bytes] = None,
        header_filename: Optional[str] = None,
        header_media_type: str = "document",
    ) -> Dict[str, Any]:
        """
        Send WhatsApp Template Message to a recipient phone number.
        Verified endpoint: POST /api/wpbox/sendtemplatemessage
        
        Supports both JSON payload and multipart upload for PDF attachments.
        """
        normalized_phone = self.normalize_phone(phone)
        if not normalized_phone:
            return {
                "success": False,
                "status": "error",
                "message": "Invalid or missing recipient phone number.",
            }

        url = f"{self.base_url}/api/wpbox/sendtemplatemessage"
        
        # Prepare components list
        components_list = components or []

        # If sending multipart file upload (e.g. invoice PDF)
        if header_media_bytes:
            files = {
                "header_media": (
                    header_filename or "document.pdf",
                    header_media_bytes,
                    "application/pdf" if header_media_type == "document" else "application/octet-stream",
                )
            }
            data_payload = {
                "phone": normalized_phone,
                "template_name": template_name.strip(),
                "template_language": template_language.strip(),
                "header_media_type": header_media_type,
                "header_filename": header_filename or "document.pdf",
                "components": json.dumps(components_list),
            }
            if self.company_id:
                data_payload["company_id"] = self.company_id

            try:
                response = requests.post(
                    url,
                    headers=self._get_headers(is_multipart=True),
                    data=data_payload,
                    files=files,
                    timeout=self.timeout,
                )
                return self._parse_send_response(response, data_payload)
            except requests.exceptions.RequestException as e:
                return {
                    "success": False,
                    "status": "error",
                    "message": f"HTTP request failed: {str(e)}",
                }

        # Otherwise standard JSON payload
        json_payload = {
            "phone": normalized_phone,
            "template_name": template_name.strip(),
            "template_language": template_language.strip(),
            "components": components_list,
        }
        if self.company_id:
            json_payload["company_id"] = self.company_id

        try:
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=json_payload,
                timeout=self.timeout,
            )
            return self._parse_send_response(response, json_payload)
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "status": "error",
                "message": f"HTTP request failed: {str(e)}",
            }

    def send_direct_message(
        self,
        phone: str,
        message: str,
    ) -> Dict[str, Any]:
        """
        Send direct WhatsApp text message (within active customer service window).
        Verified endpoint: POST /api/wpbox/sendmessage
        """
        normalized_phone = self.normalize_phone(phone)
        url = f"{self.base_url}/api/wpbox/sendmessage"
        
        payload = {
            "phone": normalized_phone,
            "message": message,
        }
        if self.company_id:
            payload["company_id"] = self.company_id

        try:
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=payload,
                timeout=self.timeout,
            )
            return self._parse_send_response(response, payload)
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "status": "error",
                "message": f"HTTP request failed: {str(e)}",
            }

    def _parse_send_response(
        self, response: requests.Response, payload: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Parse OminiFlow backend response into a uniform outcome dictionary."""
        status_code = response.status_code
        try:
            res_data = response.json()
        except Exception:
            res_data = {"raw": response.text}

        is_success = (
            status_code in (200, 201)
            and res_data.get("status") in ("success", True)
            or bool(res_data.get("message_id"))
        )

        message_id = res_data.get("message_id")
        message_wamid = res_data.get("message_wamid") or res_data.get("fb_message_id")
        error_msg = None

        if not is_success:
            error_msg = res_data.get("message") or res_data.get("errMsg") or f"HTTP {status_code}: {response.text[:200]}"

        return {
            "success": is_success,
            "status": "success" if is_success else "error",
            "status_code": status_code,
            "message_id": message_id,
            "message_wamid": message_wamid,
            "message": res_data.get("message", "Message processed"),
            "error": error_msg,
            "response": res_data,
            "payload": payload,
        }
