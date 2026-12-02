"""Cooperative operator controls, independent of the financial writer lease."""

import os
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.replay.config import canonical, fingerprint, strict_json


def _directory(store):
    directory = store.directory / "pause"
    if directory.resolve() != directory.absolute():
        raise ValueError("Linked pause directory forbidden")
    return directory


def _write(path, value):
    # Publish a complete immutable file atomically; never replace an old control.
    temp = path.parent / (uuid4().hex + ".tmp")
    try:
        with temp.open("x", encoding="utf-8") as handle:
            handle.write(canonical(value) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        if os.name == "nt":
            temp.rename(path)  # Windows refuses an existing destination.
        else:
            os.link(temp, path)
    except FileExistsError:
        if strict_json(path.read_text("utf-8")) != value:
            raise ValueError("Pause control conflict") from None
    finally:
        if temp.exists():
            temp.unlink()


def pending(store):
    directory = _directory(store)
    if not directory.exists():
        return []
    manifest = store.manifest()
    result = []
    for path in sorted(directory.glob("*.request.json")):
        if path.is_symlink():
            raise ValueError("Linked pause control forbidden")
        value = strict_json(path.read_text("utf-8"))
        identifier = str(UUID(value["request_id"]))
        if (
            path.name != identifier + ".request.json"
            or value["experiment_id"] != str(store.id)
            or value["manifest_fingerprint"] != manifest["manifest_fingerprint"]
        ):
            raise ValueError("Pause identity mismatch")
        state = "PAUSE_REQUESTED"
        for suffix, status in (
            ("confirmed", "PAUSED_BY_OPERATOR"),
            ("resumed", "RESUMED"),
        ):
            marker = directory / (identifier + "." + suffix + ".json")
            if marker.is_symlink():
                raise ValueError("Linked pause acknowledgement forbidden")
            if marker.exists():
                record = strict_json(marker.read_text("utf-8"))
                if record["request_fingerprint"] != fingerprint(value):
                    raise ValueError("Pause acknowledgement identity mismatch")
                state = status
        if state != "RESUMED":
            result.append((value, state))
    return result


def status(store):
    requests = pending(store)
    state = "RUNNABLE"
    if requests:
        state = (
            "PAUSE_REQUESTED"
            if any(s == "PAUSE_REQUESTED" for _, s in requests)
            else "PAUSED_BY_OPERATOR"
        )
    return dict(
        operator_state=state, pause_request_ids=[v["request_id"] for v, _ in requests]
    )


def request(store):
    # Validate the database boundary read-only, without taking a writer lease.
    with store.connect():
        pass
    if pending(store):
        return status(store)
    directory = _directory(store)
    directory.mkdir(exist_ok=True)
    value = dict(
        request_id=str(uuid4()),
        experiment_id=str(store.id),
        manifest_fingerprint=store.manifest()["manifest_fingerprint"],
        requested_at=datetime.now(UTC).isoformat(),
    )
    _write(directory / (value["request_id"] + ".request.json"), value)
    return status(store)


def confirm(store, con):
    requests = pending(store)
    if not requests:
        return False
    checkpoint = con.execute(
        "SELECT sequence,event_hash,phase FROM journal ORDER BY sequence DESC LIMIT 1"
    ).fetchone()
    for value, state in requests:
        if state == "PAUSE_REQUESTED":
            _write(
                _directory(store) / (value["request_id"] + ".confirmed.json"),
                dict(
                    request_fingerprint=fingerprint(value),
                    checkpoint=None if checkpoint is None else dict(checkpoint),
                    confirmed_at=datetime.now(UTC).isoformat(),
                ),
            )
    return True


def resume(store):
    # Called only by the sole writer, on an explicit Resume invocation.
    for value, state in pending(store):
        if state == "PAUSED_BY_OPERATOR":
            _write(
                _directory(store) / (value["request_id"] + ".resumed.json"),
                dict(
                    request_fingerprint=fingerprint(value),
                    resumed_at=datetime.now(UTC).isoformat(),
                ),
            )
