from app.core.index import *
def handle_report(this, message, data, userId, threadId, type):
    print(f"[report] handle_report CALLED userId={userId} threadId={threadId} type={type}")
    try:
        target_uid = None
        uids = extractUids(data) or []
        print(f"[report] uids={uids!r}")
        if uids:
            target_uid = uids[0]
        else:
            quote = getattr(data, "quote", None)
            if quote:
                ownerId = getattr(quote, "ownerId", None)
                if ownerId:
                    target_uid = str(ownerId)
        print(f"[report] target_uid={target_uid!r}")
        text = (getattr(message, "text", "") or "").strip()
        parts = text.split(" ", 1)
        if not target_uid:
            help_text = f"Use {this.prefix}report [@tag] [content]"
            print(f"[report] no target_uid -> sendMWarning: {help_text!r}")
            result = this.sendMWarning(help_text, userId, threadId, type, data=data)
            print(f"[report] sendMWarning result={result!r}")
            return
        content = parts[1].strip() if len(parts) > 1 else ""
        try:
            this.sendReport(
                user_id=target_uid, type=ThreadType.USER, reason=0, content=content
            )
            this.sendMSuccess(
                f"Successfully reported user {target_uid} to Zalo system.",
                userId,
                threadId,
                type,
                data=data,
            )
        except Exception as api_err:
            print(f"[report] sendReport EXCEPTION: {api_err}")
            import traceback
            traceback.print_exc()
            this.sendMFailed(
                f"Failed to send report. Details: {api_err}", userId, threadId, type, data=data
            )
    except Exception as e:
        print(f"[report] OUTER EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        this.sendMFailed(
            f"An error occurred during processing: {e}", userId, threadId, type, data=data
        )
dependencies = {
    "name": "report",
    "permission": 4,
    "description": "Report violating user to Zalo system",
    "cooldown": 15,
    "main": handle_report,
}