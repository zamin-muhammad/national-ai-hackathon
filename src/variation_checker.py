import difflib


def passes_variation_check(message: str, seen_messages: list) -> bool:
    print(
        "[Variation Checker] Checking message against "
        f"{len(seen_messages)} seen messages"
    )

    if message == "":
        print(
            "[Variation Checker] FAIL — too similar to a previous message "
            "(ratio: 1.00)"
        )
        return False

    if not seen_messages:
        print("[Variation Checker] PASS — message is sufficiently unique")
        return True

    message_lower = message.lower()
    for msg in seen_messages:
        if not isinstance(msg, str):
            continue

        ratio = difflib.SequenceMatcher(None, message_lower, msg.lower()).ratio()
        if ratio >= 0.85:
            print(
                "[Variation Checker] FAIL — too similar to a previous message "
                f"(ratio: {ratio:.2f})"
            )
            return False

    print("[Variation Checker] PASS — message is sufficiently unique")
    return True
