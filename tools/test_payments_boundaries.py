"""Keep insurance workflow ownership separate while permitting payment support."""
from pathlib import Path
import tempfile
import unittest

from check_payment_handoffs import check_domain_boundary, check_runtime_targets


class PaymentsBoundaries(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="payment-boundaries-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.payment = self.root / "payments/payment-review"
        (self.payment / "scripts").mkdir(parents=True)
        self.packages = {
            "payment-review": self.payment,
            "claim-review": self.root / "insurance/claim-review",
            "shared-architecture": self.root / "enterprise-functions-technology/shared-architecture",
        }
        self.catalog = [
            {"name": "payment-review", "category": "Payments"},
            {"name": "claim-review", "category": "Insurance"},
            {"name": "shared-architecture", "category": "Enterprise Functions & Technology"},
        ]

    def check_routes(self, route):
        return check_domain_boundary(self.catalog, self.packages, {"intents": {"review": route}})

    def test_payment_terms_and_shared_support_remain_valid(self):
        errors = self.check_routes({"target": "payment-review", "support": ["shared-architecture"],
                                    "limitations": ["Safeguarding is not deposit insurance."]})
        self.assertEqual(errors, [])

    def test_insurance_primary_support_and_role_routes_are_rejected(self):
        for route in [{"target": "claim-review"},
                      {"target": "payment-review", "support": ["claim-review"]},
                      {"target": "payment-review", "role_targets": {"payer": "claim-review"}},
                      {"planned": "claim-review"}]:
            with self.subTest(route=route):
                self.assertTrue(self.check_routes(route))

    def test_physical_insurance_owner_cannot_be_hidden_by_catalog_category(self):
        self.catalog[1]["category"] = "Payments"
        self.assertTrue(self.check_routes({"target": "claim-review"}))

    def test_insurance_package_cannot_be_placed_under_payments(self):
        self.catalog[0]["category"] = "Insurance"
        self.assertTrue(self.check_routes({"target": "payment-review"}))

    def test_imported_insurance_helpers_are_rejected(self):
        script = self.payment / "scripts/domain.py"
        for code in ["import insurance_contract\n",
                     "from insurance_foundation import run\n",
                     "from skills.insurance.claim_review import evaluate\n"]:
            with self.subTest(code=code):
                script.write_text(code)
                self.assertTrue(self.check_routes({"target": "payment-review"}))

    def test_unimported_copied_insurance_helper_is_rejected(self):
        (self.payment / "scripts/insurance_foundation.py").write_text("VERSION = '1'\n")
        self.assertTrue(self.check_routes({"target": "payment-review"}))

    def test_payment_and_neutral_helper_imports_remain_valid(self):
        (self.payment / "scripts/domain.py").write_text(
            "from payment_foundation import run\nimport decimal\n")
        self.assertEqual(self.check_routes({"target": "payment-review"}), [])

    def test_runtime_routes_cannot_bypass_router_check(self):
        script = self.payment / "scripts/domain.py"
        for code in ["x = {'target_skill': 'claim-review'}",
                     "handoff('missing-review', 'reason', [])",
                     "ROUTE_SANCTIONS = 'retired-review'",
                     "def route():\n return 'route-specialist', 'missing-review', 'reason'\n"]:
            with self.subTest(code=code):
                script.write_text(code)
                self.assertTrue(check_runtime_targets(self.catalog, self.packages))

    def test_runtime_shared_target_remains_available(self):
        (self.payment / "scripts/domain.py").write_text("x = {'target_skill': 'shared-architecture'}")
        self.assertEqual(check_runtime_targets(self.catalog, self.packages), [])


if __name__ == "__main__":
    unittest.main()
