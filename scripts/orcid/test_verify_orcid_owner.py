import io
import json
import unittest
from unittest.mock import Mock
from verify_orcid_owner import authenticate, verify_response, EXPECTED, ENDPOINT

class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.response = {"orcid": EXPECTED, "scope": "/authenticate",
                         "token_type": "bearer", "access_token": "synthetic"}
    def test_valid(self):
        self.assertEqual(verify_response(self.response), EXPECTED)
    def test_wrong_identity(self):
        self.response["orcid"] = "0000-0000-0000-0000"
        with self.assertRaises(ValueError):
            verify_response(self.response)
    def test_wrong_scope(self):
        self.response["scope"] = "/activities/update"
        with self.assertRaises(ValueError):
            verify_response(self.response)
    def test_missing_token(self):
        del self.response["access_token"]
        with self.assertRaises(ValueError):
            verify_response(self.response)
    def test_missing_secret(self):
        with self.assertRaises(ValueError):
            authenticate("", "abcdef")
    def test_exchange_mock(self):
        opener = Mock()
        opener.open.return_value = io.BytesIO(json.dumps(self.response).encode())
        self.assertEqual(authenticate("synthetic-secret", "abcdef", opener), EXPECTED)
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, ENDPOINT)
        self.assertEqual(request.get_method(), "POST")
        self.assertIn(b"grant_type=authorization_code", request.data)

if __name__ == "__main__":
    unittest.main()
