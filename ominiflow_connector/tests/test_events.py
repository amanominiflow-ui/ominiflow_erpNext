"""
Unit tests for Event Handling & Parameter Interpolation
======================================================
Tests template parameter extraction, variable sorting, jinja expressions,
and phone lookup logic.
"""

import unittest
from ominiflow_connector.api.events import build_template_parameters, resolve_recipient_phone


class MockDoc(dict):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.__dict__ = self

    def get(self, key, default=None):
        return super().get(key, default)


class TestEventHelpers(unittest.TestCase):

    def test_build_template_parameters_document_fields(self):
        doc = MockDoc(
            customer_name="John Doe",
            grand_total=1500.0,
            currency="INR",
            due_date="2026-08-30",
        )
        mapping = MockDoc(
            variables=[
                {"placeholder": "{{1}}", "source_type": "Document Field", "field_name": "customer_name"},
                {"placeholder": "{{2}}", "source_type": "Document Field", "field_name": "grand_total"},
                {"placeholder": "{{3}}", "source_type": "Static Value", "static_value": "Immediate"},
            ]
        )

        params, error = build_template_parameters(doc, mapping)
        self.assertIsNone(error)
        self.assertEqual(len(params), 3)
        self.assertEqual(params[0]["text"], "John Doe")
        self.assertEqual(params[1]["text"], "1500.0")
        self.assertEqual(params[2]["text"], "Immediate")

    def test_build_template_parameters_unsorted_placeholders(self):
        # Variables placed out of order in child table should be sorted by index {{1}}, {{2}}
        doc = MockDoc(a="First", b="Second")
        mapping = MockDoc(
            variables=[
                {"placeholder": "{{2}}", "source_type": "Document Field", "field_name": "b"},
                {"placeholder": "{{1}}", "source_type": "Document Field", "field_name": "a"},
            ]
        )

        params, error = build_template_parameters(doc, mapping)
        self.assertIsNone(error)
        self.assertEqual(params[0]["text"], "First")
        self.assertEqual(params[1]["text"], "Second")

    def test_resolve_recipient_phone_priorities(self):
        # 1. Custom mapping field takes priority
        doc1 = MockDoc(custom_whatsapp="+919999988888", contact_mobile="+911111122222")
        mapping1 = MockDoc(recipient_phone_field="custom_whatsapp")
        settings = MockDoc(phone_field="contact_mobile", default_country_code="+91")
        self.assertEqual(resolve_recipient_phone(doc1, mapping1, settings), "+919999988888")

        # 2. Standard document field fallback
        doc2 = MockDoc(contact_mobile="9876543210")
        mapping2 = MockDoc(recipient_phone_field="")
        self.assertEqual(resolve_recipient_phone(doc2, mapping2, settings), "+919876543210")


if __name__ == "__main__":
    unittest.main()
