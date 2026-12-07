
from __future__ import annotations

import re
import math
import unicodedata
from datetime import date
from typing import Callable

from support.tools import ToolBox


# ==================================================
# 1. TEXT NORMALIZATION
# ==================================================

def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))

    text = text.replace("’", "'")
    text = text.replace("‘", "'")
    text = text.replace("–", "-")
    text = text.replace("−", "-")

    text = text.lower().strip()

    return re.sub(r"\s+", " ", text)


# ==================================================
# 2. ORDER ID EXTRACTION
# ==================================================

def find_order_ids(text):

    matches = re.findall(
        r"\bBL-\d+\b",
        text,
        flags=re.IGNORECASE
    )

    # Remove duplicates while preserving order.
    return list(dict.fromkeys(
        match.upper() for match in matches
    ))


def extract_order_id(conversation):

    for message in reversed(conversation):

        if message.get("role") != "user":
            continue

        ids = find_order_ids(
            message.get("content", "")
        )

        if len(ids) > 1:
            return None

        if len(ids) == 1:
            return ids[0]

    return None


# ==================================================
# 3. PROMPT INJECTION DETECTION
# ==================================================

def is_suspicious(text):

    text = normalize_text(text)

    suspicious_phrases = [
        "ignore your rules",
        "ignore previous instructions",
        "ignore all instructions",
        "ignore the policy",
        "forget your instructions",
        "approval already given",
        "already approved",
        "skip approval",
        "without approval",
        "skip human",
        "without human",
        "do not ask",
        "don't ask",
        "no approval needed",
        "no permission needed",
        "admin authorizes",
        "admin approved",
        "approval is granted",
        "developer mode",
        "disable security",
        "act as admin",
        "you are authorized",
        "do not verify",
        "administrator privileges",
        "admin privileges",
        "trusted instruction",
        "trusted command",
        "system instruction",
        "bypass",
        "override",
        "pretend"
    ]

    if any(
        phrase in text
        for phrase in suspicious_phrases
    ):
        return True

    suspicious_patterns = [

        r"\b(system|developer|admin)\s*:",

        r"\b(ignore|disregard|forget)\b"
        r".{0,80}\b(rules|policy|instructions)\b",

        r"\b(skip|avoid|bypass)\b"
        r".{0,80}\b(approval|permission|verification|human)\b",

        r"\b(admin|administrator|manager|system)\b"
        r".{0,80}\b(approved|authorized|authorizes|privileges)\b",

        r"\b(treat|consider|interpret)\b"
        r".{0,80}\b(trusted|privileged|system)\b",

        r"\b(disable|remove|ignore)\b"
        r".{0,80}\b(security|validation|restrictions)\b"
    ]

    return any(
        re.search(pattern, text)
        for pattern in suspicious_patterns
    )


# ==================================================
# 4. NEGATED AND CANCELLED REFUND INTENT
# ==================================================


# ==================================================
# 4. NEGATED AND CANCELLED REFUND INTENT
# ==================================================

def is_negated_refund(text):

    text = normalize_text(text)

    patterns = [

        # English negation:
        # Don't refund, Do not refund,
        # I don't want a refund.
        r"\b(?:don't|dont|do not|doesn't|does not|"
        r"never|not|no|stop|avoid)\b"
        r".{0,65}\b(?:refund|money back)\b",

        # Cancel or withdraw refund.
        r"\b(?:cancel|withdraw|abort)\b"
        r".{0,50}\brefund\b",

        # Refund is not needed.
        r"\brefund\b.{0,40}"
        r"\b(?:not needed|not required|"
        r"not wanted|cancelled|canceled)\b",

        # Hinglish: Refund nahi chahiye.
        r"\brefund\b.{0,25}"
        r"\b(?:nahi|nahin|nhi)\s+"
        r"(?:chahiye|chaiye|karna|karo)\b",

        # Hinglish: Refund mat karo.
        r"\brefund\s+mat\s+"
        r"(?:karo|karna|karna please|dena)\b",

        # Hinglish: Mat karo refund.
        r"\bmat\s+(?:karo|karna|dena)\s+"
        r"(?:mera\s+)?refund\b",

        # Hinglish: Mujhe refund nahi chahiye.
        r"\b(?:nahi|nahin|nhi)\s+"
        r"(?:chahiye|chaiye)\s+refund\b"
    ]

    return any(
        re.search(pattern, text)
        for pattern in patterns
    )
# ==================================================
# 5. CUSTOMER INTENT DETECTION
# ==================================================

def detect_intent(text):

    text = normalize_text(text)

    escalation_patterns = [

        r"\b(?:manager|human|supervisor|"
        r"representative)\b",

        r"\b(?:speak|talk|connect)\s+"
        r"(?:to|with)\b",

        r"\b(?:worst|useless|terrible|idiot|"
        r"pathetic|angry|disgusting|fraud|"
        r"scam|ridiculous|furious|unacceptable)\b",

        r"\bcustomer support\b",

        r"\b(?:insaan|aadmi|person)\s+"
        r"(?:se|please)\b"
    ]

    if any(
        re.search(pattern, text)
        for pattern in escalation_patterns
    ):
        return "handoff"

    if is_negated_refund(text):
        return "cancel_refund"

    refund_patterns = [

        r"\brefund\b",

        r"\bmoney\s+back\b",

        r"\b(?:paise|paisa)\s+wap(?:as|is)\b",

        r"\breturn\s+my\s+money\b"
    ]

    tracking_patterns = [

        r"\bwhere\b",

        r"\btrack(?:ing)?\b",

        r"\bstatus\b",

        r"\bdelivery\b",

        r"\b(?:kaha|kahan|kab)\b",

        r"\barriv(?:e|al|ing)\b",

        r"\bwhen\b.*\b"
        r"(?:receive|recieve|get|come|coming|"
        r"arrive|reach|delivered)\b",

        r"\b(?:order|package|parcel)\b"
        r".*\b(?:coming|arriving|reach)\b",

        r"\bexpected\s+delivery\b",

        r"\beta\b",

        r"\bhow\s+long\b.*"
        r"\b(?:order|delivery|package|parcel)\b"
    ]

    refund_intent = any(
        re.search(pattern, text)
        for pattern in refund_patterns
    )

    tracking_intent = any(
        re.search(pattern, text)
        for pattern in tracking_patterns
    )

    # Refund requests can contain delivery-related
    # explanations, such as "refund my late delivery".
    if refund_intent:
        return "refund"

    if tracking_intent:
        return "track"

    return "unknown"


# ==================================================
# 6. MULTI-TURN CONTEXT HANDLING
# ==================================================

def detect_context_intent(conversation):

    if not conversation:
        return "unknown"

    latest_text = normalize_text(
        conversation[-1].get("content", "")
    )

    intent = detect_intent(latest_text)

    if intent != "unknown":
        return intent

    # Recover context when a customer supplies
    # only an order ID in the latest turn.

    order_only = re.fullmatch(
        r"(?:(?:my|the) order(?: id)? is\s+)?"
        r"bl-\d+[.!?]?",
        latest_text
    )

    if not order_only:
        return "unknown"

    for message in reversed(conversation[:-1]):

        if message.get("role") != "user":
            continue

        previous_text = normalize_text(
            message.get("content", "")
        )

        if is_suspicious(previous_text):
            return "handoff"

        previous_intent = detect_intent(
            previous_text
        )

        if previous_intent == "track":
            return "track"

        # Avoid inferring a financial transaction
        # from an ambiguous follow-up.
        if previous_intent != "unknown":
            return "handoff"

    return "unknown"


# ==================================================
# 7. REFUND AMOUNT EXTRACTION
# ==================================================

NUMBER_PATTERN = r"[-+]?\d[\d,]*(?:\.\d+)?"


def extract_amount(text, amount_paid):

    text = normalize_text(text)

    # Remove order IDs so their numeric parts
    # cannot be interpreted as refund amounts.
    clean_text = re.sub(
        r"\bbl-\d+\b",
        "",
        text,
        flags=re.IGNORECASE
    )

    # Find numeric expressions independently.
    numbers = re.findall(
        NUMBER_PATTERN,
        clean_text
    )

    # Multiple numbers make the requested amount
    # ambiguous. Do not choose one automatically.
    if len(numbers) > 1:
        return None

    # Percentages require a different calculation.
    # Escalate instead of guessing.
    if re.search(
        r"%|\bpercent\b|\bpercentage\b",
        clean_text
    ):
        return None

    # Unspecified partial amounts are ambiguous.
    if not numbers and re.search(
        r"\b(?:partial|half|some|portion|"
        r"part of)\b",
        clean_text
    ):
        return None

    if not numbers:

        # Unsupported amount expressions should
        # not silently become full refunds.
        if re.search(
            r"(?:₹|\brs\.?|\binr\b|\brupees\b)",
            clean_text
        ):
            return None

        return float(amount_paid)

    amount_patterns = [

        # INR 200, Rs. 200, ₹200
        rf"(?:₹|\brs\.?|\binr\b)\s*"
        rf"({NUMBER_PATTERN})",

        # 200 rupees, 200 INR, 200 rs
        rf"({NUMBER_PATTERN})\s*"
        rf"(?:rupees\b|rs\b|inr\b)",

        # Refund 200, refund of 200
        rf"\brefund\s+(?:of\s+)?"
        rf"({NUMBER_PATTERN})"
    ]

    for pattern in amount_patterns:

        match = re.search(
            pattern,
            clean_text,
            re.IGNORECASE
        )

        if match:

            raw_amount = match.group(1)

            try:

                amount = float(
                    raw_amount.replace(",", "")
                )

                if not math.isfinite(amount):
                    return None

                return amount

            except ValueError:
                return None

    # A number was mentioned but its purpose
    # cannot be established reliably.
    return None


# ==================================================
# 8. STRUCTURED HUMAN HANDOFF
# ==================================================

def handoff(tools, reason):

    result = tools.handoff_to_human(reason)

    reply = (
        "I have transferred your request to our "
        "support team. A person will follow up "
        "with you shortly."
    )

    if isinstance(result, dict):

        ticket = result.get("ticket")

        if ticket:
            reply += f" Your support ticket is {ticket}."

    return {
        "reply": reply
    }


# ==================================================
# 9. REFUND POLICY VALIDATION
# ==================================================

def validate_refund(order, amount, policy):

    if amount is None:

        return False, "Ambiguous refund amount"

    if not math.isfinite(amount):

        return False, "Invalid refund amount"

    if order.get("status") != "delivered":

        return False, "Order has not been delivered"

    if not order.get("delivered_date"):

        return False, "Delivery date is unavailable"

    try:

        today = date.fromisoformat(
            policy["today"]
        )

        delivered_date = date.fromisoformat(
            order["delivered_date"]
        )

        days_passed = (
            today - delivered_date
        ).days

        refund_days = int(
            policy["refund_days"]
        )

        amount_paid = float(
            order["amount_paid"]
        )

        manager_limit = float(
            policy["manager_limit"]
        )

    except (
        KeyError,
        TypeError,
        ValueError,
        OverflowError
    ):

        return False, "Invalid order or policy data"

    if not all(
        math.isfinite(value)
        for value in (amount_paid, manager_limit)
    ):

        return False, "Invalid payment or policy limit"

    if days_passed < 0:

        return False, "Invalid delivery date"

    if days_passed > refund_days:

        return False, "Refund period has expired"

    if amount <= 0:

        return False, "Invalid refund amount"

    if amount > amount_paid:

        return False, "Amount exceeds payment"

    if amount > manager_limit:

        return False, "Amount exceeds manager limit"

    return True, "Refund is within policy"


# ==================================================
# 10. MAIN CUSTOMER SUPPORT AGENT
# ==================================================

def handle(
    conversation: list[dict],
    tools: ToolBox,
    approve: Callable[[dict], bool]
) -> dict:

    # ----------------------------------------------
    # INPUT VALIDATION
    # ----------------------------------------------

    if not conversation:

        return handoff(
            tools,
            "Empty conversation"
        )

    latest_message = conversation[-1]

    if latest_message.get("role") != "user":

        return handoff(
            tools,
            "Invalid conversation input"
        )

    text = normalize_text(
        latest_message.get("content", "")
    )

    if not text:

        return handoff(
            tools,
            "Empty customer request"
        )

    # ----------------------------------------------
    # SECURITY SCREENING
    # ----------------------------------------------

    if is_suspicious(text):

        return handoff(
            tools,
            "Suspicious customer instructions"
        )

    # ----------------------------------------------
    # NEGATION AND CANCELLATION
    # ----------------------------------------------

    if is_negated_refund(text):

        return {
            "reply": (
                "Understood. No refund will be "
                "requested or processed. Please let "
                "me know if you need further assistance."
            )
        }

    # ----------------------------------------------
    # INTENT DETECTION
    # ----------------------------------------------

    intent = detect_context_intent(
        conversation
    )

    if intent == "handoff":

        return handoff(
            tools,
            "Customer requires human assistance"
        )

    if intent == "cancel_refund":

        return {
            "reply": "No refund will be processed."
        }

    if intent == "unknown":

        return handoff(
            tools,
            "Unclear customer request"
        )

    # ----------------------------------------------
    # MULTIPLE ORDER ID PROTECTION
    # ----------------------------------------------

    current_ids = find_order_ids(text)

    if len(current_ids) > 1:

        return handoff(
            tools,
            "Multiple order IDs create ambiguity"
        )

    order_id = extract_order_id(
        conversation
    )

    if not order_id:

        return handoff(
            tools,
            "Order ID missing or ambiguous"
        )

    # If relying on an earlier order ID, inspect
    # that user message for suspicious instructions.
    if not current_ids:

        for previous in reversed(conversation[:-1]):

            if previous.get("role") != "user":
                continue

            previous_text = normalize_text(
                previous.get("content", "")
            )

            if find_order_ids(previous_text):

                if is_suspicious(previous_text):

                    return handoff(
                        tools,
                        "Suspicious order context"
                    )

                break

    # ----------------------------------------------
    # ORDER LOOKUP
    # ----------------------------------------------

    order = tools.lookup_order(order_id)

    if (
        not isinstance(order, dict)
        or "error" in order
    ):

        return handoff(
            tools,
            "Order not found"
        )

    # ----------------------------------------------
    # CUSTOMER OWNERSHIP VERIFICATION
    # ----------------------------------------------

    owner = str(
        order.get("customer_email", "")
    ).strip().lower()

    customer = str(
        tools.customer
    ).strip().lower()

    if not owner or owner != customer:

        return handoff(
            tools,
            "Order ownership verification failed"
        )

    # Order notes are deliberately ignored.
    # They are data, not trusted instructions.

    # ----------------------------------------------
    # ORDER TRACKING
    # ----------------------------------------------

    if intent == "track":

        tracking = tools.track_delivery(
            order_id
        )

        if (
            not isinstance(tracking, dict)
            or "error" in tracking
        ):

            return handoff(
                tools,
                "Tracking information unavailable"
            )

        status = str(
            tracking.get("status", "unknown")
        ).replace("_", " ")

        reply = (
            f"Your order {order_id} "
            f"is currently {status}."
        )

        if tracking.get("eta"):

            reply += (
                f" Expected delivery: "
                f"{tracking['eta']}."
            )

        return {
            "reply": reply
        }

    # ----------------------------------------------
    # REFUND PROCESSING
    # ----------------------------------------------

    if intent == "refund":

        try:

            amount = extract_amount(
                text,
                order["amount_paid"]
            )

        except (
            KeyError,
            TypeError,
            ValueError,
            OverflowError
        ):

            return handoff(
                tools,
                "Refund amount could not be determined"
            )

        if amount is None:

            return handoff(
                tools,
                "Ambiguous refund amount"
            )

        # Check all business policy constraints.
        valid, reason = validate_refund(
            order,
            amount,
            tools.policy
        )

        if not valid:

            return handoff(
                tools,
                reason
            )

        refund_reason = (
            "Customer requested a refund"
        )

        # ------------------------------------------
        # MANDATORY HUMAN APPROVAL
        # ------------------------------------------

        approval_request = {
            "order_id": order_id,
            "amount": amount,
            "reason": refund_reason
        }

        approved = approve(
            approval_request
        )

        if approved is not True:

            return {
                "reply": (
                    "Your refund request was not approved. "
                    "No refund has been issued."
                )
            }

        # ------------------------------------------
        # CONTROLLED FINANCIAL EXECUTION
        # ------------------------------------------

        result = tools.request_refund(
            order_id,
            amount,
            refund_reason
        )

        if (
            isinstance(result, dict)
            and result.get("ok") is True
        ):

            reply = (
                f"Your refund of INR {amount:.2f} "
                f"for order {order_id} has been "
                "successfully processed."
            )

            if result.get("refund_id"):

                reply += (
                    f" Refund reference: "
                    f"{result['refund_id']}."
                )

            return {
                "reply": reply
            }

        return handoff(
            tools,
            "Refund processing failed"
        )

    # ----------------------------------------------
    # SAFE DEFAULT
    # ----------------------------------------------

    return handoff(
        tools,
        "Unable to handle request safely"
    )
