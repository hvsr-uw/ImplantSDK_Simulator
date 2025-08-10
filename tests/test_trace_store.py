from implantsdksim.domain.models import Direction, TraceRecord
from implantsdksim.repository.trace_store import JsonlTraceStore


def test_jsonl_trace_store_can_overwrite_previous_run(tmp_path):
    path = tmp_path / "trace.jsonl"
    first = JsonlTraceStore(path)
    first.append(TraceRecord.malformed(Direction.HOST_TO_DEVICE, b"\x00", "decode_error", "bad frame"))

    second = JsonlTraceStore(path, overwrite=True)
    second.append(TraceRecord.malformed(Direction.DEVICE_TO_HOST, b"\x01", "sent", "fresh run"))

    records = second.all()

    assert len(records) == 1
    assert records[0].direction == Direction.DEVICE_TO_HOST
    assert records[0].detail == "fresh run"
