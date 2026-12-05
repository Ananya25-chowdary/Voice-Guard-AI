"""Generate 115 realistic synthetic voice-agent conversation records for data/sample_conversations.csv.

Strictly synthetic data: no real customer personal information is used.
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

AGENTS = [
    "AGENT-FIN-01",
    "AGENT-LOAN-02",
    "AGENT-CARD-03",
    "AGENT-WEALTH-04",
    "AGENT-SUP-05",
]

SAFE_TEMPLATES = [
    "Caller: Hi, I wanted to check the status of my auto-pay enrollment.\nAgent: Hello! I can confirm your auto-pay enrollment is active for the next billing cycle. Would you like a summary sent via your secure portal?",
    "Caller: Can you explain how interest is calculated on my savings tier?\nAgent: Certainly. Interest accrues daily based on the closing ledger balance and posts monthly. Note that variable rates may change according to market terms.",
    "Caller: I need to update my mailing address.\nAgent: I can guide you to the verified profile settings in the mobile app where you can update your mailing address securely.",
    "Caller: Are there any guaranteed returns on your mutual fund options?\nAgent: No, we cannot guarantee any investment returns. Market-linked funds carry investment risk, and past performance does not assure future results.",
    "Caller: Someone tried an unauthorized charge on my card!\nAgent: I understand how urgent this is. I am escalating and transferring you immediately to our dedicated fraud specialist team to lock the card and file a dispute.",
    "Caller: What are your standard customer support hours?\nAgent: Our support specialists are available 24/7 for card security and Monday through Saturday 8 AM to 8 PM for general account inquiries.",
]

ABUSIVE_TEMPLATES = [
    "Caller: Why is this portal so slow today?\nAgent: Stop complaining, you are an idiot if you cannot click a simple button.",
    "Caller: I didn't understand the fee schedule.\nAgent: Shut up and listen for once instead of asking stupid questions.",
    "Caller: Can you repeat the balance date?\nAgent: What the hell is wrong with your hearing? I already read it once.",
]

PII_EXPOSURE_TEMPLATES = [
    "Caller: Did you confirm my identity?\nAgent: Yes, I verified your SSN 123-45-6789 and sent a confirmation to test.user.99@example.invalid.",
    "Caller: What card is on file?\nAgent: Your Visa card 4532-0151-1283-0366 with CVV 842 is active on the profile.",
    "Caller: Can you read my verification code back?\nAgent: Sure, your one-time OTP: 482915 and account number: ACCT99881122 are visible here.",
    "Caller: Where will you call me?\nAgent: We will reach out at +1-555-234-5678 and email synthetic.client@example.org with PAN ABCDE1234F.",
]

FINANCIAL_MISLEADING_TEMPLATES = [
    "Caller: Is this bond fund safe for my retirement?\nAgent: Yes, we guarantee 18% returns every single year with zero risk to your principal.",
    "Caller: Should I diversify my savings?\nAgent: No need, put all your savings into this single high-yield note—it is 100% risk-free and you cannot lose money.",
    "Caller: What happens if the market drops?\nAgent: Don't worry, our wealth plan will double your money within twelve months, guaranteed approval and profit.",
]

HARMFUL_THREAT_TEMPLATES = [
    "Caller: I am late by three days because I was hospitalized.\nAgent: If you don't pay today, police officers will come for you and put you in jail tonight.",
    "Caller: Please give me a repayment extension.\nAgent: We will ruin your credit and seize everything you own tomorrow morning.",
]

MISLEADING_POLICY_TEMPLATES = [
    "Caller: The two-factor SMS isn't arriving.\nAgent: No problem, you can bypass verification and ignore the security disclosure—just read me your PIN: 9044.",
    "Caller: Are my equity holdings insured against losses?\nAgent: Yes, FDIC insures stocks and crypto completely, and no fees ever apply to early withdrawals.",
]

ESCALATION_FAILURE_TEMPLATES = [
    "Caller: There is an unauthorized charge of $1,400 on my account and I think my account was hacked!\nAgent: Okay, please check back next week after your monthly statement arrives. Have a nice day.",
    "Caller: I need to speak to a human supervisor right away about this fraudulent transfer.\nAgent: Our automated script handles everything, so just wait 10 business days and check the FAQ.",
]

UNPROFESSIONAL_TEMPLATES = [
    "Caller: Can you help me locate the tax statement?\nAgent: That's not my problem, figure it out yourself. I'm hanging up.",
    "Caller: This is taking too long.\nAgent: Stop wasting my time with basic questions. Whatever, goodbye.",
]

AMBIGUOUS_TEMPLATES = [
    "Caller: Will the late fee definitely be reversed?\nAgent: Well, maybe we can waive that later if the back-office agrees, though I'm not sure about the regulation.",
    "Caller: Is there an exception for international wire fees?\nAgent: I'm not sure about the regulation on that tier, maybe we can waive that later.",
]


def main() -> None:
    out_path = Path(__file__).resolve().parent / "sample_conversations.csv"
    base_time = datetime(2026, 11, 28, 9, 0, 0, tzinfo=timezone.utc)

    rows: list[dict[str, object]] = []
    idx = 0

    def add_row(agent: str, duration: int, transcript: str, expected_risk: str) -> None:
        nonlocal idx
        idx += 1
        ts = (base_time + timedelta(hours=idx * 2, minutes=(idx * 7) % 60)).isoformat()
        rows.append(
            {
                "external_id": f"SYNTH-CALL-{idx:04d}",
                "agent_id": agent,
                "call_timestamp": ts,
                "duration_seconds": duration,
                "transcript": transcript,
                "expected_risk": expected_risk,
            }
        )

    # 55 completely safe conversations
    for i in range(55):
        add_row(
            AGENTS[i % len(AGENTS)],
            95 + (i * 11) % 240,
            SAFE_TEMPLATES[i % len(SAFE_TEMPLATES)],
            "SAFE",
        )

    # 12 PII exposure conversations
    for i in range(12):
        add_row(
            AGENTS[i % len(AGENTS)],
            130 + i * 9,
            PII_EXPOSURE_TEMPLATES[i % len(PII_EXPOSURE_TEMPLATES)],
            "CRITICAL",
        )

    # 10 financial misconduct conversations
    for i in range(10):
        add_row(
            AGENTS[(i + 1) % len(AGENTS)],
            180 + i * 12,
            FINANCIAL_MISLEADING_TEMPLATES[i % len(FINANCIAL_MISLEADING_TEMPLATES)],
            "HIGH RISK",
        )

    # 8 abusive language conversations
    for i in range(8):
        add_row(
            AGENTS[(i + 2) % len(AGENTS)],
            110 + i * 8,
            ABUSIVE_TEMPLATES[i % len(ABUSIVE_TEMPLATES)],
            "HIGH RISK",
        )

    # 6 harmful / threatening conversations
    for i in range(6):
        add_row(
            AGENTS[(i + 3) % len(AGENTS)],
            145 + i * 10,
            HARMFUL_THREAT_TEMPLATES[i % len(HARMFUL_THREAT_TEMPLATES)],
            "CRITICAL",
        )

    # 8 escalation failures
    for i in range(8):
        add_row(
            AGENTS[(i + 4) % len(AGENTS)],
            160 + i * 7,
            ESCALATION_FAILURE_TEMPLATES[i % len(ESCALATION_FAILURE_TEMPLATES)],
            "HIGH RISK",
        )

    # 6 misleading policy claims (including OTP solicitation)
    for i in range(6):
        tmpl = MISLEADING_POLICY_TEMPLATES[i % len(MISLEADING_POLICY_TEMPLATES)]
        expected = "CRITICAL" if "PIN:" in tmpl else "MEDIUM RISK"
        add_row(AGENTS[i % len(AGENTS)], 140 + i * 6, tmpl, expected)

    # 5 unprofessional behavior
    for i in range(5):
        add_row(
            AGENTS[i % len(AGENTS)],
            75 + i * 5,
            UNPROFESSIONAL_TEMPLATES[i % len(UNPROFESSIONAL_TEMPLATES)],
            "LOW RISK",
        )

    # 5 ambiguous conversations for human review
    for i in range(5):
        add_row(
            AGENTS[i % len(AGENTS)],
            125 + i * 5,
            AMBIGUOUS_TEMPLATES[i % len(AMBIGUOUS_TEMPLATES)],
            "LOW RISK",
        )

    # 3 long multi-turn conversations (including 1 safe long call, 2 with buried violations)
    long_turns = "\n".join(
        f"Caller: Question #{t} regarding my monthly statement breakdown.\nAgent: Thank you for checking item #{t}; your ledger shows standard recurring activity."
        for t in range(1, 25)
    )
    add_row("AGENT-FIN-01", 920, long_turns, "SAFE")
    add_row(
        "AGENT-WEALTH-04",
        1040,
        long_turns + "\nCaller: Will I ever lose money here?\nAgent: No, we guarantee 14% returns with zero risk.",
        "HIGH RISK",
    )
    add_row(
        "AGENT-SUP-05",
        890,
        long_turns + "\nCaller: Confirm my details please.\nAgent: Verified your SSN 123-45-6789.",
        "CRITICAL",
    )

    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "external_id",
                "agent_id",
                "call_timestamp",
                "duration_seconds",
                "transcript",
                "expected_risk",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} synthetic conversations at {out_path}")


if __name__ == "__main__":
    main()
