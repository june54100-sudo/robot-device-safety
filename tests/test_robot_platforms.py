"""C41 (D-067): 플랫폼 이름 허용 목록 판정."""
import pytest

from src.robot_platforms import MULTIPLE, NOT_ROBOT, OTHER_ROBOT, is_robot, platform


@pytest.mark.parametrize("brand, expected", [
    ("MAZOR X SYSTEM", "Mazor"),
    ("3.0 RIO® ROBOTIC ARM - MICS", "Mako"),
    ("MAKO ROBOTIC ARM 3.1", "Mako"),
    ("VELYS SAW INTERFACE RIGHT", "VELYS"),
    ("REAL INTELLIGENCE CORI", "CORI"),
    ("Real Intelligence Robotic Drill", "CORI"),
    ("NAVIO HANDPIECE", "NAVIO"),
    ("EXCELSIUS GPS", "ExcelsiusGPS"),
    ("ROSA ONE", "ROSA"),
    ("neuromate stereotactic robot", "neuromate"),
    ("STEALTH AUTOGUIDE", "Stealth Autoguide"),
    ("STEALTHSTATION¿ S8 SYSTEM", NOT_ROBOT),
    ("FUSION ENT NAVIGATION SYSTEM", NOT_ROBOT),
    ("HANDPIECE MICS", NOT_ROBOT),        # 플랫폼 이름 없는 부속품은 빠진다(D-067 한계)
    ("REAMER HANDLE OFFSET", NOT_ROBOT),
    ("PERIOSTEUM ELEVATOR", NOT_ROBOT),   # 단어 경계: 다른 단어 속 RIO는 맞지 않는다
    ("ROSACEA PROBE", NOT_ROBOT),         # ROSA 단어 경계
    ("CORIOLIS DRILL", NOT_ROBOT),
    ("SPINE ROBOTIC GUIDE", OTHER_ROBOT),
    ("", NOT_ROBOT),
    (None, NOT_ROBOT),
])
def test_platform(brand, expected):
    assert platform(brand) == expected


def test_multiple_platforms_in_one_report():
    assert platform(["MAZOR X SYSTEM", "ROSA ONE"]) == MULTIPLE
    assert platform(["MAZOR X SYSTEM", "MAZOR X ARM"]) == "Mazor"


def test_is_robot():
    assert is_robot("Mazor") and is_robot(OTHER_ROBOT) and is_robot(MULTIPLE) and not is_robot(NOT_ROBOT)
