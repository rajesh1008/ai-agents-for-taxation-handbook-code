"""Chapter 69: exposure of Chapter 65's faults and the work decision."""
from chapters.ch69_future import exposure_exp, lab69, work_exp


def test_exposure_counts():
    out = exposure_exp.main()
    assert out["y2026"] == {"periodic": 4, "audit": 6, "never": 6,
                            "transaction": 1}
    assert out["y2030"]["transaction"] == 2
    assert out["firm_caught"] == 17


def test_work_share():
    out = work_exp.main()
    assert out["person_decides"] == 18 and out["worth_doing"] == 68


def test_lab_passes():
    assert lab69.main()["pass"]
