"""
Dữ liệu policy / FAQ giả lập.

PDF nói: "students just need to create some dummy data that simulates real data".
Mỗi intent của Lab 2 có một mục tương ứng để Policy Retrieval Node tra cứu.
"""

from __future__ import annotations

from typing import Dict


POLICIES: Dict[str, Dict[str, str]] = {
    "activate_my_card": {
        "title": "Card Activation Policy",
        "snippet": (
            "To activate a new card, customers can use the mobile app "
            "(Card → Activate), call the 24/7 hotline 1900-xxxx, or use any "
            "of our ATMs with their issued PIN. Activation usually takes "
            "fewer than 5 minutes once the request is confirmed."
        ),
    },
    "age_limit": {
        "title": "Account Age Eligibility",
        "snippet": (
            "Standard accounts require the applicant to be at least 18 years "
            "old. For applicants aged 15-17, a Junior account is available "
            "with parental consent. Identity verification documents are mandatory."
        ),
    },
    "apple_pay_or_google_pay": {
        "title": "Mobile Wallet Support",
        "snippet": (
            "Both Apple Pay and Google Pay are supported for all eligible debit "
            "and credit cards. Customers can add a card by tapping 'Add to "
            "Wallet' in the mobile app. If activation fails, ensure the card is "
            "not blocked and the device OS is up to date."
        ),
    },
    "atm_support": {
        "title": "ATM Support",
        "snippet": (
            "If an ATM swallows your card, captures cash, or fails during a "
            "transaction, please record the ATM ID and timestamp. Contact "
            "support within 24 hours so the case can be reconciled. Refunds "
            "for failed dispenses are typically processed within 3-7 business "
            "days."
        ),
    },
    "automatic_top_up": {
        "title": "Automatic Top-up",
        "snippet": (
            "Automatic top-up can be configured in Settings → Auto Top-up. "
            "You may select a threshold balance and a fixed amount to be added "
            "from your linked source account. Top-ups are executed within "
            "minutes; failures are retried up to 3 times."
        ),
    },
    "balance_not_updated_after_bank_transfer": {
        "title": "Bank Transfer Not Reflected",
        "snippet": (
            "Domestic bank transfers usually settle within minutes via the 24/7 "
            "fast-transfer system, but inter-bank transfers may take up to 1 "
            "business day. If the balance has not been updated after that, "
            "submit the transfer reference number for investigation."
        ),
    },
    "balance_not_updated_after_cheque_or_cash_deposit": {
        "title": "Cheque or Cash Deposit Not Reflected",
        "snippet": (
            "Cash deposits at the branch are credited the same day. Cheque "
            "deposits are subject to clearing and may take 1-3 business days. "
            "If the balance is still missing after that period, please provide "
            "the deposit slip number."
        ),
    },
    "beneficiary_not_allowed": {
        "title": "Beneficiary Restriction",
        "snippet": (
            "Some beneficiaries may be blocked due to compliance rules, daily "
            "limits, or unverified accounts. Customers can verify the "
            "beneficiary in the app and may need to complete additional KYC if "
            "the recipient is international."
        ),
    },
    "cancel_transfer": {
        "title": "Transfer Cancellation",
        "snippet": (
            "Transfers can be cancelled only if they are still in the 'pending' "
            "state. Once a transfer has been credited to the recipient's "
            "account, cancellation requires the recipient's bank to cooperate. "
            "Always submit cancellation requests as soon as possible."
        ),
    },
    "card_about_to_expire": {
        "title": "Card Renewal",
        "snippet": (
            "A new card is automatically issued 30 days before expiry and "
            "delivered to the registered address within 7-10 business days. "
            "Customers can also request expedited delivery via the app."
        ),
    },
}


# Fallback khi intent ngoài 10 nhãn đã train
DEFAULT_POLICY = {
    "title": "General Banking Support",
    "snippet": (
        "Thank you for contacting us. We will review your case and follow our "
        "standard customer support procedures. For urgent issues such as fraud, "
        "lost cards, or unauthorized transactions, please call the 24/7 hotline."
    ),
}


def get_policy(intent: str) -> Dict[str, str]:
    """Trả về policy theo intent; nếu không tìm thấy, trả fallback."""
    return POLICIES.get(intent, DEFAULT_POLICY)
