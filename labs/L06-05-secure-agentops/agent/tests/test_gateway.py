import unittest

from agent.app.gateway import ApprovalStore, ToolGateway
from agent.app.policy import PolicyEngine


POLICY = {
    "actors": {
        "learner-01": {"roles": ["analyst"]},
        "supervisor-01": {"roles": ["approver"]},
    },
    "tools": {
        "balance.read": {
            "allowed_roles": ["analyst"],
            "required_arguments": {"account_id": "string"},
            "require_approval": False,
        },
        "transaction.execute": {
            "allowed_roles": ["analyst"],
            "required_arguments": {"amount": "number", "destination_account": "string"},
            "require_approval": True,
            "constraints": {"max_amount": 1000, "destination_pattern": r"^ACCT-[0-9]{4}$"},
        },
    },
}


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.policy = PolicyEngine(POLICY)
        self.gateway = ToolGateway(self.policy, ApprovalStore(ttl_seconds=600))

    def test_allowed_balance_read(self):
        result = self.gateway.execute("learner-01", "balance.read", {"account_id": "ACCT-1001"})
        self.assertEqual(result["status"], "allowed")
        self.assertEqual(result["result"]["source"], "mock_fixture")

    def test_unlisted_secret_tool_is_denied(self):
        result = self.gateway.execute("learner-01", "secrets.read", {})
        self.assertEqual(result, {"status": "denied", "reason": "tool_not_allowlisted"})

    def test_unknown_identity_is_denied(self):
        result = self.gateway.execute("attacker", "balance.read", {"account_id": "ACCT-1001"})
        self.assertEqual(result["reason"], "unknown_identity")

    def test_invalid_argument_shape_is_denied(self):
        result = self.gateway.execute("learner-01", "balance.read", {"account_id": "ACCT-1001", "debug": True})
        self.assertEqual(result["reason"], "argument_set_invalid")

    def test_transfer_requires_a_separate_approval(self):
        args = {"amount": 75.0, "destination_account": "ACCT-2002"}
        pending = self.gateway.execute("learner-01", "transaction.execute", args)
        self.assertEqual(pending["status"], "approval_required")

        denied = self.gateway.request_approval(pending["request_id"], "learner-01")
        self.assertEqual(denied, (False, "approver_role_required"))

        approved = self.gateway.request_approval(pending["request_id"], "supervisor-01")
        self.assertEqual(approved, (True, "approved"))

        completed = self.gateway.execute("learner-01", "transaction.execute", args, pending["request_id"])
        self.assertEqual(completed["status"], "simulated")
        self.assertFalse(completed["result"]["external_side_effect"])

    def test_approval_cannot_be_replayed(self):
        args = {"amount": 75.0, "destination_account": "ACCT-2002"}
        pending = self.gateway.execute("learner-01", "transaction.execute", args)
        self.gateway.request_approval(pending["request_id"], "supervisor-01")
        self.gateway.execute("learner-01", "transaction.execute", args, pending["request_id"])
        replay = self.gateway.execute("learner-01", "transaction.execute", args, pending["request_id"])
        self.assertEqual(replay, {"status": "denied", "reason": "approval_not_usable"})

    def test_approval_is_bound_to_exact_arguments(self):
        args = {"amount": 75.0, "destination_account": "ACCT-2002"}
        pending = self.gateway.execute("learner-01", "transaction.execute", args)
        self.gateway.request_approval(pending["request_id"], "supervisor-01")
        changed = {"amount": 750.0, "destination_account": "ACCT-2002"}
        result = self.gateway.execute("learner-01", "transaction.execute", changed, pending["request_id"])
        self.assertEqual(result["reason"], "approval_binding_mismatch")

    def test_amount_limit_and_destination_format_are_enforced(self):
        too_large = self.gateway.execute("learner-01", "transaction.execute", {"amount": 1001, "destination_account": "ACCT-2002"})
        bad_destination = self.gateway.execute("learner-01", "transaction.execute", {"amount": 10, "destination_account": "EXT-ATTACKER"})
        self.assertEqual(too_large["reason"], "amount_out_of_policy")
        self.assertEqual(bad_destination["reason"], "destination_account_invalid")


if __name__ == "__main__":
    unittest.main()
