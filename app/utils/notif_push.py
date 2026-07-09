"""Firebase Cloud Messaging helpers for sending push notifications."""


from firebase_admin import messaging


def send_push(tokens: list[str], title: str, body: str, data: dict | None = None) -> dict:
    """Send a push notification via FCM to a single token or multiple tokens."""
    if data is None:
        data = {}
    try:
        if len(tokens) == 1:
            msg = messaging.Message(
                notification=messaging.Notification(title=title, body=body),
                data=data,
                token=tokens[0]
            )
            response = messaging.send(msg)
            return {"success": 1, "failure": 0, "results": [response]}
        else:
            mm = messaging.MulticastMessage(
                notification=messaging.Notification(title=title, body=body),
                data=data,
                tokens=tokens
            )
            resp = messaging.send_multicast(mm)
            return {
                "success": resp.success_count,
                "failure": resp.failure_count,
                "results": resp.responses
            }
    except Exception as e:
        return {"success": 0, "failure": len(tokens), "error": str(e)}