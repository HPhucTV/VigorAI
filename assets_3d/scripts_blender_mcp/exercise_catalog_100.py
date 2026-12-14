# [OWNER: M2] Master Catalog & 4-Part Vietnamese Coaching Guides cho 100 Bai tap (VigorAI)
"""
Quan ly dong bo 100 bai tap:
  - 39 bai tap hien co (tu catalog_existing_39.json, dong bo canh bao BadForm da sua co sinh hoc)
  - 25 bai Gym Strength & Hypertrophy moi
  - 18 bai Calisthenics / Bodyweight moi
  - 18 bai Core / Day khang luc / Cardio-HIIT moi

Cung cap:
  - build_100_catalog() -> (exercises_list, guides_dict) voi kiem tra toan ven 11 Mat_Muscle_*
  - write_mock_m2_exercises_json(exercises_list, asset_meta_by_code, out_path)
  - write_exercise_coaching_guide_dart(guides_dict, out_path)
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent

VALID_MUSCLE_MATERIALS = frozenset({
    "Mat_Muscle_Chest",
    "Mat_Muscle_Shoulders",
    "Mat_Muscle_Biceps",
    "Mat_Muscle_Triceps",
    "Mat_Muscle_Back_Lats",
    "Mat_Muscle_Traps",
    "Mat_Muscle_Abs_Core",
    "Mat_Muscle_Glutes",
    "Mat_Muscle_Quads",
    "Mat_Muscle_Hamstrings",
    "Mat_Muscle_Calves",
})

VALID_EQUIPMENT_TYPES = frozenset({
    "BARBELL",
    "DUMBBELL",
    "CABLE",
    "MACHINE",
    "BODYWEIGHT",
    "KETTLEBELL",
    "BAND",
    "CARDIO",
})


def _std_keyframes(
    ecc_breath: str = "Hít vào",
    iso_breath: str = "Giữ lõi",
    con_breath: str = "Thở ra",
) -> dict[str, Any]:
    return {
        "eccentric": {"start": 0.0, "end": 0.45, "breath": ecc_breath, "frames": [0, 45]},
        "isometric": {"start": 0.45, "end": 0.55, "breath": iso_breath, "frames": [45, 55]},
        "concentric": {"start": 0.55, "end": 1.0, "breath": con_breath, "frames": [55, 100]},
    }


def _new_ex(
    code: str,
    name_vi: str,
    name_en: str,
    equipment_type: str,
    primary: list[str],
    secondary: list[str],
    stabilizers: list[str],
    bad_warnings: list[str],
    setup_guide: dict[str, str],
    setup_steps: list[str],
    ecc_detail: str,
    iso_detail: str,
    con_detail: str,
    cue: str,
    bad_details: list[dict[str, str]],
    keyframes: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    ex_json = {
        "id": f"ex-{code.lower()}",
        "code": code,
        "name_vi": name_vi,
        "name_en": name_en,
        "equipment_type": equipment_type,
        "model_3d_glb_url": f"assets/3d_bundled/clips/{code.lower()}.glb",
        "asset_checksum": "",
        "primary_muscles": primary,
        "secondary_muscles": secondary,
        "stabilizer_muscles": stabilizers,
        "phase_keyframes": keyframes or _std_keyframes(),
        "bad_form_warnings": bad_warnings,
        "setup_guide": setup_guide,
        "bundled": True,
        "clips": ["Anim_GoodForm", "Anim_BadForm"],
    }
    guide = {
        "setupSteps": setup_steps,
        "eccentricDetail": ecc_detail,
        "isometricDetail": iso_detail,
        "concentricDetail": con_detail,
        "mindMuscleCue": cue,
        "badFormDetails": bad_details,
    }
    return ex_json, guide


# Sync lai canh bao BadForm cho mot so bai trong 39 bai cu de khop 100% voi Anim_BadForm da sua
_FIXED_39_WARNING_UPDATES: dict[str, tuple[list[str], list[dict[str, str]]]] = {
    "PLANK": (
        [
            "Sụp võng thắt lưng xuống thảm do mất gồng cơ bụng",
            "Ngẩng rướn cổ nhìn thẳng lên trước gây mỏi đốt sống cổ",
        ],
        [
            {
                "error": "Sụp võng thắt lưng xuống thảm và rướn ngẩng cổ nhìn về trước.",
                "risk": "Tăng áp lực chèn ép đĩa đệm thắt lưng (Lumbar Hyperlordosis) và căng cơ cổ.",
                "fix": "Cuộn nhẹ xương chậu (Posterior Pelvic Tilt), siết cứng bụng–mông và giữ mắt nhìn xuống sàn.",
            },
        ],
    ),
    "WALKING_LUNGE": (
        [
            "Đầu gối chân trước đổ chụm vào trong (Knee Valgus) khi hạ người",
            "Đổ thân người quá sâu về trước mất giữ trục cột sống",
        ],
        [
            {
                "error": "Đầu gối chân trước đổ chụm vào trong (Knee Valgus) và gập thân quá mức về trước.",
                "risk": "Tăng lực xoắn lên sụn chêm, dây chằng chéo trước (ACL) và khớp gối.",
                "fix": "Mở gối chân trước hướng thẳng theo mũi bàn chân thứ hai, giữ thân dựng thẳng tự nhiên.",
            },
        ],
    ),
    "STANDING_CALF_RAISE": (
        [
            "Nhún nhanh biên độ ngắn ở phần trên, không hạ hết gót chân xuống đáy",
            "Nhổm gập đầu gối lấy đà làm mất tải bắp chân",
        ],
        [
            {
                "error": "Nhún quá nhanh biên độ ngắn ở trên (nảy gân Achilles) mà không hạ sâu gót chân.",
                "risk": "Mất kích thích phì đại cơ Gastrocnemius và dễ gây viêm gân gót chân.",
                "fix": "Hạ chậm 3 giây cho gót xuống hết tầm dưới mép bục, dừng 1 giây rồi nhón hết cỡ lên đỉnh.",
            },
        ],
    ),
}


def _build_new_61_entries() -> list[tuple[dict[str, Any], dict[str, Any]]]:
    e = _new_ex
    items: list[tuple[dict[str, Any], dict[str, Any]]] = [
        # =====================================================================
        # A. 25 BAI GYM STRENGTH & HYPERTROPHY MOI
        # =====================================================================
        e(
            "INCLINE_BARBELL_BENCH_PRESS",
            "Đẩy ngực trên với tạ đòn",
            "Incline Barbell Bench Press",
            "BARBELL",
            ["Mat_Muscle_Chest"],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Triceps"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Hạ thanh đòn trôi quá cao lên cổ/xương đòn thay vì ngực trên",
                "Xòe rộng khuỷu tay 90 độ ngang vai gây chèn ép khớp vai",
            ],
            {"bench_angle_deg": "30–35°", "grip": "Rộng hơn vai 1.3–1.5x", "arm_angle": "Khuỷu khép 45–60°"},
            [
                "Chỉnh tựa ghế dốc lên góc 30–35° vừa đủ để tập trung vào sợi ngực trên (Clavicular Head) mà không dồn hết vào vai.",
                "Đạp chắc hai bàn chân xuống sàn, ép chặt hai bả vai xuống ghế và nắm đòn rộng hơn vai một chút.",
            ],
            "2–3 giây · Hít sâu, hạ thanh đòn có kiểm soát chạm nhẹ vùng ngực trên (dưới xương đòn 3–5 cm), khuỷu khép 45–60°.",
            "0.5 giây · Dừng nhẹ không bật nảy trên ngực, giữ cổ tay thẳng đứng vuông góc mặt sàn.",
            "1–1.5 giây · Thở ra dứt khoát, đẩy đòn theo quỹ đạo hơi chéo lên ngay phía trên vai.",
            "Tưởng tượng bóp hai bắp tay trong hướng vào nhau để ép sợi ngực trên hoạt động tối đa.",
            [{
                "error": "Xòe khuỷu tay ngang 90° và để thanh đòn trôi cao về phía cổ họng.",
                "risk": "Chèn ép gân cơ chóp xoay (Shoulder Impingement) và nguy cơ mất kiểm soát vùng cổ.",
                "fix": "Khép khuỷu tay ~45–60° so với thân, luôn đưa thanh đòn hạ đúng đường ngang ngực trên.",
            }],
        ),
        e(
            "DECLINE_BARBELL_BENCH_PRESS",
            "Đẩy ngực dưới với tạ đòn",
            "Decline Barbell Bench Press",
            "BARBELL",
            ["Mat_Muscle_Chest"],
            ["Mat_Muscle_Triceps", "Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Xòe rộng khuỷu tay quá 75 độ khi hạ tạ",
                "Bật nảy thanh đòn khỏi lồng ngực dưới và nhổm mông khỏi ghế",
            ],
            {"bench_angle_deg": "-15° đến -20°", "grip": "Rộng hơn vai 1.3x", "foot_placement": "Móc chặt đệm chân"},
            [
                "Móc chặt hai cổ chân vào đệm cố định của ghế dốc xuống (-15° đến -20°).",
                "Khóa hai bả vai xuống đệm ghế, nắm đòn chắc với ngón cái vòng khóa thanh đòn (Full Grip).",
            ],
            "2–3 giây · Hít vào giữ chặt ngực, hạ thanh đòn theo phương thẳng đứng xuống vùng ngực dưới (Sternum thấp).",
            "0.5 giây · Chạm nhẹ ngực dưới với khuỷu khép ~45–55°, tuyệt đối không thả nảy.",
            "1–1.5 giây · Thở ra, đạp mạnh đẩy thanh đòn thẳng lên vị trí khóa nhẹ ngay trên ngực.",
            "Gồng chặt cơ ngực dưới để kéo hai cánh tay khép về đường giữa thân người.",
            [{
                "error": "Xòe khuỷu 90° và bật nảy thanh đòn lên khỏi xương ức.",
                "risk": "Chấn thương bao khớp vai trước và đụng giập xương sườn/xương ức.",
                "fix": "Giữ góc khuỷu 45–55° và dừng 0.5 giây có kiểm soát ở điểm chạm ngực dưới.",
            }],
        ),
        e(
            "DUMBBELL_CHEST_FLY",
            "Ép ngực ngang với tạ đơn",
            "Dumbbell Chest Fly",
            "DUMBBELL",
            ["Mat_Muscle_Chest"],
            ["Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Biceps", "Mat_Muscle_Abs_Core"],
            [
                "Hạ hai cánh tay quá sâu ra sau mặt phẳng vai gây rách bao khớp vai trước",
                "Khóa thẳng cứng khuỷu tay tạo lực xoắn lớn lên khớp khuỷu",
            ],
            {"bench_angle_deg": "0° (Ghế phẳng)", "elbow_position": "Hơi cong cố định 15–20°", "range_of_motion": "Ngừng ngang mặt phẳng vai"},
            [
                "Nằm ngửa vững trên ghế phẳng, hai tay nâng tạ hướng lòng bàn tay vào nhau với khuỷu hơi chùng cố định ~15–20°.",
                "Ép bả vai xuống ghế và hơi ưỡn nhẹ lồng ngực trước khi mở tay.",
            ],
            "2.5–3 giây · Hít sâu, mở rộng hai vòng cung tay sang ngang cho đến khi tạ ngang độ cao mặt phẳng ngực/vai.",
            "0.5–1 giây · Giữ cảm giác căng giãn sợi ngực, giữ nguyên góc cong khuỷu tay.",
            "1–1.5 giây · Thở ra, ép hai khuỷu tay vòng cung khép lại hướng vào nhau như ôm một thân cây lớn.",
            "Dùng cơ ngực kéo hai cùi chỏ lại gần nhau chứ không chạm va hai quả tạ.",
            [{
                "error": "Hạ tạ tụt sâu quá mặt phẳng vai và duỗi thẳng đơ khớp khuỷu tay.",
                "risk": "Căng rách cơ ngực lớn tại điểm bám xương cánh tay và đau mặt trước vai.",
                "fix": "Giữ khuỷu hơi chùng 15–20° cố định và dừng hạ khi bắp tay trên song song mặt sàn.",
            }],
        ),
        e(
            "PEC_DECK_FLY",
            "Ép ngực máy Pec Deck",
            "Pec Deck Machine Fly",
            "MACHINE",
            ["Mat_Muscle_Chest"],
            ["Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Đẩy nhô vai về phía trước mất khóa xương bả vai",
                "Để tay cầm giật kéo quá sâu ra sau lưng khi hết hiệp",
            ],
            {"seat_height": "Tay cầm ngang giữa ngực", "bench_position": "Lưng dán sát đệm", "elbow_position": "Chùng nhẹ ~15–20°"},
            [
                "Chỉnh độ cao ghế sao cho khi cầm tay nắm, cánh tay nằm song song mặt sàn ngang giữa ngực.",
                "Tựa sát lưng và đầu vào đệm, ép bả vai xuống thấp không nhún vai.",
            ],
            "2–3 giây · Hít vào, mở chậm hai cần máy ra cho tới khi ngực căng sâu ngang vai.",
            "0.5–1 giây · Dừng giữ siết cứng hai bên bầu ngực ở điểm hai tay khép sát trước mặt.",
            "1–1.5 giây · Thở ra, dùng cơ ngực ép mạnh hai cần máy tiến vào giữa.",
            "Dán lưng sát đệm và ép từ khuỷu tay hướng vào tâm ngực.",
            [{
                "error": "Nhổm vai chồm về trước để kéo hai tay chạm nhau và thả tay trôi quá sâu về sau.",
                "risk": "Cơ vai trước cướp hết lực ép ngực và làm giãn quá mức bao khớp vai.",
                "fix": "Giữ hai vai ép chặt vào đệm ghế suốt cả hiệp, dừng mở ở góc ~180° ngang thân.",
            }],
        ),
        e(
            "DUMBBELL_PULLOVER",
            "Kéo tạ đơn qua đầu trên ghế",
            "Dumbbell Pullover",
            "DUMBBELL",
            ["Mat_Muscle_Back_Lats", "Mat_Muscle_Chest"],
            ["Mat_Muscle_Triceps"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Ưỡn võng thắt lưng lên quá cao khỏi mặt ghế khi vươn tạ ra sau",
                "Gập sâu khớp khuỷu quá 90 độ biến động tác thành bài tay sau",
            ],
            {"bench_angle_deg": "0° (Ghế phẳng)", "elbow_position": "Hơi cong cố định ~15°", "grip": "Đan hai tay đỡ mặt đĩa tạ trên"},
            [
                "Nằm ngửa dọc trên ghế phẳng, hai tay tạo hình kim cương đỡ chắc dưới mặt đĩa trên của một quả tạ đơn.",
                "Gồng chặt cơ bụng ép thắt lưng ổn định trên đệm ghế, khuỷu hơi cong nhẹ ~15°.",
            ],
            "2.5–3 giây · Hít sâu mở rộng lồng ngực, hạ tạ vòng cung qua đầu về sau tới ngang độ cao mặt ghế.",
            "0.5 giây · Cảm nhận độ kéo giãn dài suốt từ xô tới ngực trên trước khi kéo lại.",
            "1.5 giây · Thở ra, gồng cơ xô và ngực kéo tạ vòng cung trở lại vị trí trên ngực.",
            "Khóa cố định góc khuỷu tay và kéo bằng cách nhấn hai nách xuống hướng về hông.",
            [{
                "error": "Võng thắt lưng khỏi ghế và gập sâu khuỷu tay biến thành đẩy tay sau.",
                "risk": "Căng thắt lưng dưới và mất hoàn toàn tác dụng giãn xô – lồng ngực.",
                "fix": "Gồng cơ bụng giữ lưng dưới sát ghế, chỉ gập khuỷu nhẹ 15–20° cố định.",
            }],
        ),
        e(
            "T_BAR_ROW",
            "Kéo lưng chữ T trên máy",
            "T-Bar Row",
            "BARBELL",
            ["Mat_Muscle_Back_Lats", "Mat_Muscle_Traps"],
            ["Mat_Muscle_Biceps", "Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Hamstrings"],
            [
                "Gù tròn lưng dưới khi nghiêng người kéo tạ nặng",
                "Giật đứng thẳng thân người lên quá cao để lấy đà",
            ],
            {"torso_angle_deg": "Gập thân 35–45°", "stance": "Rộng bằng vai, gối hơi chùng", "grip": "Tay cầm V-grip dưới đòn"},
            [
                "Đứng hai chân kẹp hai bên thanh đòn chữ T, chùng nhẹ đầu gối và đẩy hông ra sau gập thân ~40°.",
                "Giữ lưng phẳng thẳng tự nhiên từ gáy tới xương cụt và nắm chắc tay cầm chữ V.",
            ],
            "2–2.5 giây · Hít vào, hạ tạ xuống có kiểm soát để hai xương bả vai mở trượt nhẹ về trước.",
            "0.5–1 giây · Ép chặt hai bả vai vào giữa cột sống khi tay cầm chạm sát bụng dưới/ngực.",
            "1–1.5 giây · Thở ra dứt khoát, kéo khuỷu tay sát sườn hướng lên trần.",
            "Cố định góc lưng ~40°, chỉ kéo khuỷu tay hướng lên trần như đang gài túi quần.",
            [{
                "error": "Cong gù lưng dưới và giật thẳng thân đứng dậy lấy đà khi kéo tạ nặng.",
                "risk": "Thoát vị đĩa đệm L4–L5 do lực cắt lớn trên cột sống thắt lưng.",
                "fix": "Giảm bớt mức tạ, siết chặt bụng giữ góc lưng không đổi và dừng nửa giây ở đỉnh.",
            }],
        ),
        e(
            "CHEST_SUPPORTED_DUMBBELL_ROW",
            "Kéo lưng sấp trên ghế dốc tạ đơn",
            "Chest-Supported Dumbbell Row",
            "DUMBBELL",
            ["Mat_Muscle_Back_Lats", "Mat_Muscle_Traps"],
            ["Mat_Muscle_Biceps", "Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Nhổm ngực rời khỏi mặt đệm ghế dốc để giật vai lấy đà",
                "Nhún vai lên cao sát tai thay vì kéo bả vai về sau",
            ],
            {"bench_angle_deg": "30–40° dốc lên", "grip": "Lòng bàn tay hướng vào nhau", "range_of_motion": "Ép bả vai ở đỉnh"},
            [
                "Chỉnh ghế dốc 30–40°, nằm úp sao cho phần ngực trên chạm vào mép trên của đệm tựa.",
                "Hai chân tỳ chắc xuống sàn hoặc bệ ghế, hai tay cầm tạ đơn thả thẳng vuông góc sàn.",
            ],
            "2.5 giây · Hít sâu, hạ tạ xuống chậm cho cơ xô và lưng giữa giãn hết biên độ.",
            "0.5–1 giây · Ép chặt hai bả vai vào nhau ở đỉnh động tác, ngực vẫn tỳ sát đệm.",
            "1–1.5 giây · Thở ra, kéo khuỷu tay chếch ra sau hướng về phía hông.",
            "Dán chặt xương ức vào đệm ghế — không dùng lưng dưới hay ngực nhổm dậy trợ lực.",
            [{
                "error": "Nhổm phần ngực rời khỏi đệm ghế và giật vai theo quán tính.",
                "risk": "Làm mất lợi thế cô lập lưng trên an toàn và tăng nguy cơ căng cơ cổ/vai.",
                "fix": "Luôn nhấn phần ngực tiếp xúc hoàn toàn với đệm ghế suốt toàn bộ rep.",
            }],
        ),
        e(
            "BARBELL_SHRUG",
            "Nhún cầu vai với tạ đòn",
            "Barbell Shrug",
            "BARBELL",
            ["Mat_Muscle_Traps"],
            ["Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Xoay tròn khớp vai về trước rồi ra sau (Shoulder Rolling)",
                "Ngả lưng ra sau hoặc gập khuỷu tay kéo tạ bằng bắp tay trước",
            ],
            {"grip_width": "Rộng bằng hoặc nhỉnh hơn vai", "torso_angle_deg": "Đứng thẳng tự nhiên", "range_of_motion": "Nhún thẳng lên hướng tai"},
            [
                "Đứng thẳng hai chân rộng bằng hông, nắm thanh đòn thẳng tay ngay trước đùi với khoảng cách rộng hơn hông.",
                "Giữ khuỷu tay thẳng (chùng nhẹ rất ít), mắt nhìn thẳng về trước.",
            ],
            "2 giây · Hít vào, thả hạ vai xuống hết mức để cơ cầu vai giãn hoàn toàn.",
            "1 giây · Giữ đỉnh nhún tối đa, siết cứng cơ cầu vai trên ngay dưới dái tai.",
            "1 giây · Thở ra, nhún thẳng hai đầu vai lên theo phương thẳng đứng hướng về phía tai.",
            "Chỉ chuyển động thẳng đứng LÊN – XUỐNG như thang máy; không quay tròn khớp vai.",
            [{
                "error": "Xoay tròn khớp vai và hơi ngả người ra sau để giật tạ nặng.",
                "risk": "Chèn ép gân chóp xoay khi khớp vai xoay dưới tải trọng nặng.",
                "fix": "Đứng thẳng lưng giữ cánh tay buông thõng như dây cáp, chỉ nhún thẳng vai lên trên.",
            }],
        ),
        e(
            "DUMBBELL_SHRUG",
            "Nhún cầu vai với tạ đơn",
            "Dumbbell Shrug",
            "DUMBBELL",
            ["Mat_Muscle_Traps"],
            ["Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Gập khuỷu tay dùng cơ tay trước kéo tạ lên",
                "Xoay tròn vai về phía trước làm gù lưng trên",
            ],
            {"grip": "Giữ tạ ở hai bên hông", "elbow_position": "Thẳng tự nhiên", "torso_angle_deg": "Thẳng hoặc hơi chúi 5°"},
            [
                "Cầm hai quả tạ đơn ở hai bên hông (lòng bàn tay hướng vào đùi), đứng thẳng gồng nhẹ cơ lõi.",
                "Hơi ưỡn ngực, thả lỏng vai xuống thấp làm vị trí xuất phát.",
            ],
            "2 giây · Hít vào, kiểm soát hạ hai vai xuống sâu tránh để tạ giật rơi tự do.",
            "1 giây · Giữ 1 giây siết cứng hai bên cầu vai ở điểm cao nhất.",
            "1 giây · Thở ra, nhún thẳng hai vai hướng lên hai bên tai.",
            "Khóa thẳng khớp khuỷu — hãy tưởng tượng hai cánh tay chỉ là móc sắt treo tạ.",
            [{
                "error": "Gập khuỷu tay và xoay tròn vai về phía trước khi hạ tạ.",
                "risk": "Mất tải vào cơ Traps và gây căng tức bao khớp vai trước.",
                "fix": "Giữ hai tay buông thẳng bên hông và chỉ nhún vai theo phương thẳng đứng.",
            }],
        ),
        e(
            "ARNOLD_PRESS",
            "Đẩy vai xoay tay kiểu Arnold",
            "Arnold Dumbbell Press",
            "DUMBBELL",
            ["Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Triceps", "Mat_Muscle_Traps"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Ngả võng thắt lưng quá mức về sau khi đẩy tạ qua đầu",
                "Xoay cổ tay qua nhanh hoặc không xoay đủ nửa vòng phía trước",
            ],
            {"bench_angle_deg": "80–85° (Ngồi tựa thẳng)", "grip": "Lòng bàn tay hướng vào mặt ở đáy", "range_of_motion": "Xoay mở 180° khi đẩy lên"},
            [
                "Ngồi tựa sát lưng vào ghế dốc đứng (~85°), giữ hai tạ đơn ngay trước vai trên với lòng bàn tay hướng về phía mặt.",
                "Khóa chặt cơ lõi ép lưng dưới ổn định trên đệm tựa, không võng lưng.",
            ],
            "2.5 giây · Hít vào, hạ tạ xuống đồng thời xoay lòng bàn tay khép dần quay về hướng mặt.",
            "0.5 giây · Dừng nhẹ trước cằm/ngực trên với khuỷu tay khép gọn phía trước thân.",
            "1.5 giây · Thở ra, vừa đẩy lên vừa xoay mở lòng bàn tay hướng về trước cho tới gần đỉnh đầu.",
            "Chuyển động xoay và đẩy phải quyện mượt thành một đường xoắn liên tục.",
            [{
                "error": "Võng ngửa lưng dưới khỏi ghế đệm và đẩy giật nhanh bỏ qua pha xoay trước mặt.",
                "risk": "Chèn ép đốt sống thắt lưng và bỏ lỡ kích thích vào bó vai trước/giữa.",
                "fix": "Giảm nhẹ tạ so với Shoulder Press thường, dán chặt lưng vào đệm và xoay đủ nhịp.",
            }],
        ),
        e(
            "DUMBBELL_REAR_DELT_FLY",
            "Dang tạ đơn gập người cho vai sau",
            "Dumbbell Rear Delt Fly",
            "DUMBBELL",
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Traps"],
            ["Mat_Muscle_Back_Lats"],
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Hamstrings"],
            [
                "Giật bật thân người đứng dậy lấy đà để vung tạ lên cao",
                "Kéo khép hai bả vai quá sớm làm cơ lưng giữa gánh thay vai sau",
            ],
            {"torso_angle_deg": "Gập thân gần song song sàn (~70°)", "elbow_position": "Hơi cong 15–20°", "grip": "Lòng bàn tay hướng vào nhau"},
            [
                "Đẩy hông ra sau gập thân trên gần song song sàn (~70°), giữ lưng phẳng và gối chùng nhẹ.",
                "Cầm hai tạ đơn nhẹ thả buông xuống ngay dưới ngực, khuỷu hơi cong cố định.",
            ],
            "2 giây · Hít vào, hạ chậm tạ về dưới ngực không để va chạm mạnh hay văng quán tính.",
            "0.5–1 giây · Giữ hai tay ngang tầm vai ở đỉnh động tác cảm nhận bó vai sau căng chặt.",
            "1–1.5 giây · Thở ra, vươn rộng hai tay sang ngang theo hình chữ T như đang quét rộng hai vách tường.",
            "Đẩy mu bàn tay ra xa thân thay vì cố kéo giật về phía cột sống.",
            [{
                "error": "Dùng lực lưng giật đứng người dậy để văng tạ lên cao và nhún cầu vai.",
                "risk": "Cơ lưng dưới và Traps trên gánh hết tải, dễ đau cổ vai gáy.",
                "fix": "Chọn tạ nhẹ vừa kiểm soát, giữ thân bất động và đẩy rộng tay ra hai bên.",
            }],
        ),
        e(
            "DUMBBELL_FRONT_RAISE",
            "Nâng tạ đơn ra trước cho vai trước",
            "Dumbbell Front Raise",
            "DUMBBELL",
            ["Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Chest"],
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Traps"],
            [
                "Đung đưa hông ngả lưng ra sau vung tạ lên quá cao vượt tầm mắt",
                "Nhún cầu vai lên sát tai theo nhịp nâng",
            ],
            {"stance": "Rộng bằng hông", "elbow_position": "Chùng nhẹ ~10–15°", "range_of_motion": "Nâng ngang tầm vai"},
            [
                "Đứng thẳng người, hai chân rộng bằng hông, cầm tạ đơn đặt phía trước đùi trên.",
                "Hạ thấp hai vai xa tai, siết cứng cơ bụng chống lắc thân người.",
            ],
            "2 giây · Hít vào, hạ chậm tạ về trước đùi mà không để chạm nảy lấy đà.",
            "0.5 giây · Dừng giữ khi cánh tay song song mặt sàn ngang đúng tầm vai.",
            "1 giây · Thở ra, nâng thẳng cánh tay về phía trước lên ngang vai (không cao quá trán).",
            "Chỉ nâng lên ngang tầm vai; vượt cao hơn sẽ kéo bả vai và Traps vào gánh hộ.",
            [{
                "error": "Ngả lưng ra sau đẩy hông tới trước để vung tạ lên quá cao vượt đỉnh đầu.",
                "risk": "Chèn ép thắt lưng dưới và cướp lực cơ Delta trước.",
                "fix": "Siết cơ mông và bụng khóa cố định hông, chỉ nâng tạ dừng ở độ cao ngang vai.",
            }],
        ),
        e(
            "BARBELL_UPRIGHT_ROW",
            "Kéo thanh đòn thẳng đứng cho vai",
            "Barbell Upright Row",
            "BARBELL",
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Traps"],
            ["Mat_Muscle_Biceps"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Nắm hai tay quá hẹp sát nhau và kéo thanh đòn quá cao tới cằm gây kẹt gân vai",
                "Lắc hông ngả người ra sau giật thanh đòn",
            ],
            {"grip_width": "Rộng bằng hoặc hơn vai (tránh nắm quá hẹp)", "range_of_motion": "Kéo tối đa ngang ngực trên", "torso_angle_deg": "Đứng thẳng vững"},
            [
                "Nắm thanh đòn rộng tối thiểu bằng độ rộng vai (giúp khớp vai xoay ngoài tự nhiên, an toàn hơn nắm hẹp).",
                "Đứng thẳng gồng cơ lõi, giữ thanh đòn sát phía trước đùi trên.",
            ],
            "2 giây · Hít vào, hạ thanh đòn thẳng xuống dọc sát thân người.",
            "0.5 giây · Dừng nhẹ khi khuỷu tay lên ngang tầm vai (thanh đòn ngang ngực trên).",
            "1–1.5 giây · Thở ra, dẫn lực từ hai khuỷu tay kéo hướng sang ngang và lên trên.",
            "Dẫn bằng khuỷu tay và DỪNG khi thanh đòn ngang ngực trên để bảo vệ mỏm cùng vai.",
            [{
                "error": "Nắm hẹp tay sát giữa đòn và kéo cao lên chạm cằm khiến khuỷu vọt cao hơn vai.",
                "risk": "Gây hội chứng kẹt mỏm cùng vai (Shoulder Impingement) rất phổ biến.",
                "fix": "Mở rộng tay nắm bằng vai và chỉ kéo thanh đòn dừng ngang phần ngực trên.",
            }],
        ),
        e(
            "PREACHER_CURL",
            "Cuốn tạ trên ghế Preacher",
            "Preacher Curl",
            "BARBELL",
            ["Mat_Muscle_Biceps"],
            [],
            ["Mat_Muscle_Shoulders"],
            [
                "Nhổm mông/ngực rời khỏi mặt đệm dốc để giật tạ lên",
                "Duỗi khóa giật đột ngột khớp khuỷu tay ở điểm thấp nhất dưới đáy",
            ],
            {"seat_height": "Nách tựa vừa đỉnh đệm dốc", "arm_angle": "Bắp tay ép sát đệm", "range_of_motion": "Không khóa giật khớp khuỷu ở đáy"},
            [
                "Chỉnh chiều cao ghế sao cho hai nách tỳ gọn lên mép trên đệm dốc 45°, hai bắp tay áp sát mặt đệm.",
                "Cầm thanh đòn EZ hoặc thanh thẳng thoải mái với cổ tay thẳng.",
            ],
            "2.5–3 giây · Hít sâu, hạ tạ chậm xuống tới gần thẳng tay (chừa ~10–15° độ chùng bảo vệ gân nhị đầu).",
            "0.5 giây · Dừng chủ động ở gần đáy không buông thả giật khớp khuỷu.",
            "1–1.5 giây · Thở ra, ép chặt bắp tay xuống đệm và cuốn mạnh thanh đòn lên ngang vai.",
            "Ép hai mặt sau bắp tay dính chặt vào đệm dốc — tuyệt đối không nhổm mông phụ lực.",
            [{
                "error": "Nhổm người khỏi ghế giật tạ lên và buông thẳng giật khớp khuỷu ở đáy.",
                "risk": "Rách/viêm điểm bám gân cơ nhị đầu xa tại nếp gấp khuỷu tay khi tải căng tối đa.",
                "fix": "Luôn giữ chút độ chùng 10–15° an toàn dưới đáy và hạ tạ thật chậm 3 giây.",
            }],
        ),
        e(
            "CONCENTRATION_CURL",
            "Ngồi cuốn tạ đơn cô lập một tay",
            "Dumbbell Concentration Curl",
            "DUMBBELL",
            ["Mat_Muscle_Biceps"],
            [],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core"],
            [
                "Giật ngả thân người ra sau để kéo tạ lên khi mỏi",
                "Để bắp tay sau trượt rời khỏi mặt trong đùi mất điểm tỳ",
            ],
            {"seat_height": "Ngồi mép ghế, chân mở rộng", "elbow_position": "Tỳ mặt sau bắp tay vào mặt trong đùi", "torso_angle_deg": "Hơi nghiêng giữ cố định"},
            [
                "Ngồi trên mép ghế phẳng mở rộng hai đùi, tỳ mặt sau bắp tay phải vững vào mặt trong đùi phải (trên gối).",
                "Tay trái đặt nhẹ lên đùi trái giữ ổn định thân người, cánh tay cầm tạ thả thẳng tự nhiên.",
            ],
            "2.5 giây · Hít vào, hạ chậm quả tạ xuống gần thẳng tay mà vẫn giữ áp lực lên bắp tay trước.",
            "0.5–1 giây · Xoay nhẹ ngón út hướng lên trên và siết cứng đỉnh chuột tay trước.",
            "1.5 giây · Thở ra, cuốn tạ lên hướng về phía vai trước trong khi khuỷu giữ bất động.",
            "Coi bắp tay và mặt trong đùi là một trục hàn chết — chỉ có cẳng tay di chuyển.",
            [{
                "error": "Giật ngả thân người về sau (+18°) và nhấc khuỷu rời đùi để quăng tạ lên.",
                "risk": "Biến bài cô lập hoàn hảo thành bài vung tạ toàn thân làm giảm hẳn hiệu quả tay trước.",
                "fix": "Giảm nhẹ mức tạ, khóa chặt bắp tay ép vào đùi và cuốn chậm có kiểm soát.",
            }],
        ),
        e(
            "EZ_BAR_REVERSE_CURL",
            "Cuốn tạ ngược tay cho cẳng tay",
            "EZ-Bar Reverse Curl",
            "BARBELL",
            ["Mat_Muscle_Biceps"],
            [],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core"],
            [
                "Đưa khuỷu tay lao ra trước và vung thân người lấy đà",
                "Gập gãy cổ tay xuống dưới thay vì giữ thẳng cổ tay",
            ],
            {"grip": "Nắm úp lòng bàn tay (Pronated Grip)", "elbow_position": "Khóa sát hai bên sườn", "stance": "Rộng bằng vai"},
            [
                "Nắm thanh đòn EZ hoặc thanh thẳng theo kiểu úp lòng bàn tay hướng xuống đất (Pronated Grip).",
                "Khép hai khuỷu tay sát sườn, giữ cổ tay thẳng hàng tự nhiên với cẳng tay.",
            ],
            "2–2.5 giây · Hít vào, hạ tạ xuống chậm giữ cổ tay không bị bẻ gập.",
            "0.5 giây · Siết cứng nhóm cơ Brachioradialis ở mặt ngoài cẳng tay khi lên đỉnh.",
            "1–1.5 giây · Thở ra, cuốn thanh đòn lên hướng về ngực trên giữ khuỷu tay tại chỗ.",
            "Giữ mu bàn tay hướng lên trên và khuỷu cố định bên hông để đánh trúng cơ cẳng tay – Brachialis.",
            [{
                "error": "Đu đưa lưng và đẩy hai khuỷu tay trôi ra trước khi lên tạ.",
                "risk": "Cơ vai trước gánh hộ và tăng căng thẳng gân duỗi cổ tay (Tennis Elbow).",
                "fix": "Hạ nhẹ tạ, giữ cổ tay thẳng cứng và kẹp sát hai cùi chỏ vào sườn.",
            }],
        ),
        e(
            "DUMBBELL_TRICEP_KICKBACK",
            "Đá tạ đơn ra sau cho tay sau",
            "Dumbbell Tricep Kickback",
            "DUMBBELL",
            ["Mat_Muscle_Triceps"],
            ["Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Back_Lats"],
            [
                "Hạ thấp khuỷu tay buông thõng xuống và vung cả cánh tay như con lắc",
                "Gù lưng trên hoặc nhấp nhô thân người lấy đà",
            ],
            {"torso_angle_deg": "Gập thân ~60° lưng phẳng", "elbow_position": "Nâng cao ngang lưng cố định", "range_of_motion": "Duỗi thẳng cẳng tay ra sau"},
            [
                "Đẩy hông ra sau gập thân ~60° giữ lưng phẳng (hoặc tỳ một tay lên ghế), nâng bắp tay trên song song với thân người.",
                "Khóa bắp tay trên sát sườn ở vị trí cao ngang lưng, cẳng tay thả vuông góc sàn.",
            ],
            "2 giây · Hít vào, gập chậm cẳng tay về vuông góc 90° mà không làm rơi khuỷu tay xuống.",
            "1 giây · Giữ đỉnh duỗi thẳng cẳng tay ngang thân, siết mạnh toàn bộ bắp tay sau.",
            "1 giây · Thở ra, đá thẳng cẳng tay về phía sau đến khi cánh tay thành một đường thẳng.",
            "Khuỷu tay phải được neo cao bằng mặt lưng suốt cả hiệp — chỉ cẳng tay xoay quanh bản lề khuỷu.",
            [{
                "error": "Đu đưa bắp tay trên lên xuống theo quán tính và vung nhấp nhô thân người.",
                "risk": "Vai sau và lưng xô làm hết việc, cơ tay sau gần như không chịu tải đỉnh.",
                "fix": "Giữ nhẹ mức tạ, nâng cố định khuỷu tay ngang lưng và dừng 1 giây lúc duỗi thẳng.",
            }],
        ),
        e(
            "CABLE_OVERHEAD_TRICEP_EXT",
            "Duỗi cáp qua đầu cho tay sau",
            "Cable Overhead Tricep Extension",
            "CABLE",
            ["Mat_Muscle_Triceps"],
            [],
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Shoulders"],
            [
                "Xòe rộng hai khuỷu tay sang ngang làm mất căng đầu dài tay sau",
                "Ưỡn võng quá mức thắt lưng khi rướn tay đẩy dây cáp",
            ],
            {"pulley_height": "Thấp dưới hông hoặc ngang hông", "stance": "Chân trước chân sau (Split Stance)", "elbow_position": "Khép hướng lên trước trán"},
            [
                "Quay lưng lại máy cáp đặt ròng rọc ở mức thấp/ngang hông, bước một chân lên trước tạo thế Split Stance vững vàng.",
                "Giơ hai khuỷu tay hướng lên trần sát hai bên đầu, cầm dây thừng phía sau gáy.",
            ],
            "2.5 giây · Hít sâu, cho cẳng tay gập sâu xuống sau gáy để kéo giãn tối đa đầu dài cơ tay sau.",
            "0.5 giây · Giữ gồng chặt cơ bụng không để thắt lưng võng ra trước.",
            "1–1.5 giây · Thở ra, duỗi thẳng hai cẳng tay hướng lên phía trước trên đầu.",
            "Giữ hai cùi chỏ chĩa hướng về trước chứ không bè sang hai bên tường.",
            [{
                "error": "Xòe rộng khuỷu tay sang hai bên và ưỡn cong thắt lưng về trước.",
                "risk": "Căng quá mức khớp vai và tạo áp lực chèn ép vùng thắt lưng.",
                "fix": "Bước thế chân trước chân sau thật chắc, gồng bụng khóa sườn và giữ khuỷu tay khép gọn.",
            }],
        ),
        e(
            "FRONT_SQUAT",
            "Gánh tạ đòn phía trước vai",
            "Barbell Front Squat",
            "BARBELL",
            ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Traps"],
            ["Mat_Muscle_Hamstrings"],
            [
                "Sụp hạ hai khuỷu tay xuống thấp khiến lưng trên gù và thanh đòn lăn về trước",
                "Chụm hai đầu gối vào trong (Knee Valgus) khi đứng lên",
            ],
            {"bar_position": "Kê trên rãnh vai trước (Front Rack)", "elbow_position": "Giơ cao song song mặt sàn", "stance": "Rộng bằng vai"},
            [
                "Đặt thanh đòn nằm gọn trên phần thịt vai trước sát cổ, giơ hai khuỷu tay lên cao song song sàn (kiểu Clean Grip hoặc bắt chéo tay).",
                "Đứng chân rộng bằng vai mũi chân mở ~15°, hít sâu nén áp suất ổ bụng.",
            ],
            "2.5–3 giây · Đẩy gối về trước và ngồi thẳng đứng xuống sâu sao cho đùi song song hoặc thấp hơn sàn.",
            "0.5 giây · Giữ khuỷu tay chĩa cao ở đáy Squat, ngực dựng thẳng không đổ sụp.",
            "1.5 giây · Thở ra dứt khoát, đạp đều cả lòng bàn chân đứng thẳng lên giữ gối mở theo mũi chân.",
            "Khuỷu tay cao = Lưng thẳng! Chỉ cần giữ khuỷu không chúc xuống là tạ không bao giờ trượt.",
            [{
                "error": "Gục hai khuỷu tay xuống thấp làm gù lưng trên và gối chụm vào trong (Knee Valgus).",
                "risk": "Thanh đòn rơi trượt về trước gây gập quá tải cổ tay và xoắn khớp gối.",
                "fix": "Chủ động đẩy hai cùi chỏ hướng lên trần suốt quá trình hạ – đứng lên và mở gối sang hai bên.",
            }],
        ),
        e(
            "SUMO_DEADLIFT",
            "Kéo tạ đòn chân rộng kiểu Sumo",
            "Sumo Deadlift",
            "BARBELL",
            ["Mat_Muscle_Glutes", "Mat_Muscle_Hamstrings", "Mat_Muscle_Quads"],
            ["Mat_Muscle_Back_Lats", "Mat_Muscle_Traps"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Để hai đầu gối đổ sụp vào trong thay vì mở theo hướng mũi chân",
                "Giật nâng hông lên cao sớm (Stripper Pull) khiến lưng dưới cong gù",
            ],
            {"stance": "Mở rộng 1.5–1.8x vai, mũi chân chếch 35–45°", "grip": "Nắm đòn hẹp trong khoảng hai chân", "torso_angle_deg": "Ngực dựng thẳng hơn Conventional"},
            [
                "Đứng mở rộng chân 1.5–1.8 lần vai, xoay mũi chân chếch 35–45° và kéo ống đồng áp sát thanh đòn.",
                "Mở rộng hai gối sang hai bên hướng thẳng theo mũi chân, nắm thanh đòn thẳng ngay dưới vai.",
            ],
            "2 giây · Kiểm soát đẩy hông ra sau, hạ thanh đòn thẳng đứng dọc sát đùi – ống đồng về sàn.",
            "0.5 giây · Kéo căng thanh đòn ('Pull the Slack out') khóa chặt cơ xô trước khi nhấc tạ khỏi sàn.",
            "1–1.5 giây · Thở ra khi qua gối, 'đạp sàn tách làm đôi' và đẩy mạnh hông về trước chạm khóa.",
            "Tưởng tượng dùng hai bàn chân đẩy mạnh tách sàn sang hai bên thay vì cố giật bằng lưng.",
            [{
                "error": "Hai gối sụp vào trong và giật hông vọt lên trước lưng làm cong thắt lưng.",
                "risk": "Chấn thương khớp háng – dây chằng gối trong (MCL) và thoát vị đĩa đệm lưng dưới.",
                "fix": "Khóa hai đầu gối mở thẳng hàng mũi chân ngay từ lúc lấy hơi (Wedge in) trước khi nhấc tạ.",
            }],
        ),
        e(
            "BULGARIAN_SPLIT_SQUAT",
            "Squat một chân với ghế sau",
            "Dumbbell Bulgarian Split Squat",
            "DUMBBELL",
            ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Hamstrings"],
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Calves"],
            [
                "Đầu gối chân trước đổ chụm vào trong (Knee Valgus) và nhón gót chân trước",
                "Đặt chân quá hẹp hoặc quá xa gây mất thăng bằng nghiêng hông",
            ],
            {"foot_placement": "Mu bàn chân sau đặt nhẹ trên mặt ghế", "stance": "Bước chân trước cách ghế 2–2.5 bàn chân", "torso_angle_deg": "Thẳng (vào đùi) hoặc hơi chúi 15° (vào mông)"},
            [
                "Đứng quay lưng lại ghế phẳng, đặt nhẹ mu bàn chân sau lên đệm ghế làm điểm tựa phụ (~15% trọng lượng).",
                "Bước chân trụ ra trước khoảng 2–2.5 bàn chân, giữ hai tay cầm tạ đơn buông thẳng hai bên hông.",
            ],
            "2.5–3 giây · Hít sâu, hạ thẳng hông xuống và hơi lùi về sau đến khi đùi trước song song mặt sàn.",
            "0.5 giây · Giữ toàn bộ bàn chân trước dán phẳng xuống sàn, gối thẳng hàng mũi chân.",
            "1–1.5 giây · Thở ra, đạp mạnh qua gót và giữa bàn chân trước đẩy người đứng lên (gần hết gối).",
            "85% trọng lực dồn ở chân trước; chân sau chỉ gác nhẹ để giữ thăng bằng chứ không đạp đẩy.",
            [{
                "error": "Gối chân trước đổ sụp vào trong (Knee Valgus) và nhón gót rời khỏi sàn.",
                "risk": "Tạo áp lực xoắn rất lớn lên sụn bánh chè và dây chằng chéo khớp gối.",
                "fix": "Dán chặt gót chân trước xuống sàn và chủ động hướng xương bánh chè thẳng theo ngón chân giữa.",
            }],
        ),
        e(
            "HACK_SQUAT_MACHINE",
            "Đạp Squat trượt nghiêng trên máy",
            "Hack Squat Machine",
            "MACHINE",
            ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Hamstrings"],
            ["Mat_Muscle_Calves", "Mat_Muscle_Abs_Core"],
            [
                "Nhấc gót chân trượt khỏi bàn đạp khi hạ xuống điểm sâu",
                "Khóa cứng đầu gối đột ngột ở đỉnh động tác hoặc chụm gối vào trong",
            ],
            {"foot_plate": "Đặt hai bàn chân ở phần giữa – thấp bàn đạp", "stance": "Rộng bằng vai, mũi chân mở nhẹ", "bench_position": "Lưng & mông dán sát đệm tựa"},
            [
                "Áp sát toàn bộ lưng và mông vào đệm tựa máy Hack Squat, tỳ hai vai chắc dưới đệm vai.",
                "Đặt bàn chân phẳng rộng bằng vai ở nửa dưới bàn đạp, mở chốt an toàn.",
            ],
            "2.5–3 giây · Hít sâu, hạ chậm xe trượt cho tới khi gập sâu gối hết biên độ an toàn mà mông – gót chân không nhấc rời.",
            "0.5 giây · Dừng nhẹ dưới đáy không bật nảy bằng khớp gối.",
            "1.5 giây · Thở ra, đạp đều lòng bàn chân đẩy xe trượt lên (chừa 5° trước khi khóa thẳng gối).",
            "Dán chặt xương cụt và gót chân vào máy — ép hai gối mở nhẹ sang hai bên suốt pha đẩy.",
            [{
                "error": "Nhấc gót chân trượt trên bàn đạp, nhổm mông khỏi đệm và khóa giật khớp gối ở đỉnh.",
                "risk": "Gây quá tải gân bánh chè (Patellar Tendonitis) và chèn ép khớp gối khi khóa cứng dưới tải nặng.",
                "fix": "Đưa bàn chân tiến cao thêm 3–5 cm nếu gót bị nhấc và dừng lại trước khi đầu gối thẳng đơ.",
            }],
        ),
        e(
            "DUMBBELL_STEP_UP",
            "Bước lên bục với tạ đơn",
            "Dumbbell Step-Up",
            "DUMBBELL",
            ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Hamstrings"],
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Calves"],
            [
                "Dùng chân dưới bật nhảy đẩy người lên thay vì kéo bằng chân trên bục",
                "Đầu gối chân trụ đổ chụm vào trong (Knee Valgus) khi lên bục",
            ],
            {"foot_placement": "Đặt trọn cả bàn chân trụ lên mặt bục", "range_of_motion": "Chiều cao bục ngang hoặc dưới gối", "torso_angle_deg": "Hơi nghiêng ~10° về trước"},
            [
                "Chọn bục cao xấp xỉ độ cao đầu gối (hoặc thấp hơn một chút), đặt trọn cả bàn chân trái vững trên mặt bục.",
                "Cầm hai tạ đơn buông hai bên hông, hơi dồn trọng tâm lên chân trên bục.",
            ],
            "2.5–3 giây · Hít vào, hạ thật chậm chân sau xuống chạm nhẹ mũi chân xuống sàn như bước trên thủy tinh.",
            "0.5 giây · Siết cứng cơ mông và đứng thăng bằng vững trên một chân khi lên đỉnh bục.",
            "1–1.5 giây · Thở ra, đạp mạnh qua gót và cả lòng bàn chân trên bục kéo thân người thẳng dậy.",
            "Giữ mũi chân sau hướng lên trên ở mặt đất để ngăn bàn chân sau đạp bật trợ lực gian lận.",
            [{
                "error": "Dùng lực búng của chân dưới để nhảy lên và để gối trên bục chụm vào trong.",
                "risk": "Mất tác dụng phát triển mông – đùi chân trụ và gây xoắn khớp gối.",
                "fix": "Hạ chậm chân sau không chạm nảy và mở gối chân trụ thẳng hàng mũi chân.",
            }],
        ),
        e(
            "SEATED_CALF_RAISE",
            "Ngồi nhón bắp chân trên máy",
            "Seated Calf Raise",
            "MACHINE",
            ["Mat_Muscle_Calves"],
            [],
            [],
            [
                "Nhún bật nảy liên tục ở nửa biên độ trên mà không hạ hết gót chân",
                "Lắc thân người dùng đà nâng đệm gối",
            ],
            {"pad_position": "Đệm tỳ đặt ngay trên đầu gối trước", "foot_placement": "Đặt ụ mũi chân trên thanh kê", "range_of_motion": "Hạ sâu gót chân & dừng 1s ở đáy"},
            [
                "Ngồi thẳng trên ghế, đặt ụ mũi bàn chân lên bệ kê và khóa đệm tỳ ngay phía trên đầu gối (không tỳ lên xương bánh chè).",
                "Mở chốt an toàn, hạ sâu gót chân xuống hết mức để kéo giãn cơ bắp chân sâu (Soleus).",
            ],
            "2.5–3 giây · Hít sâu, hạ thật chậm hai gót chân xuống sâu tối đa dưới mặt bệ kê.",
            "1 giây · Dừng yên 1 giây ở điểm căng nhất dưới đáy để triệt tiêu độ nảy đàn hồi của gân gót.",
            "1–1.5 giây · Thở ra, nhón mạnh hai gót chân lên cao nhất có thể và siết cứng 0.5 giây ở đỉnh.",
            "Bài ngồi tác động chuyên sâu vào cơ Soleus giúp bắp chân dày rộng — hãy chậm rãi và đủ biên độ!",
            [{
                "error": "Nhún giật nhanh như lò xo ở nửa biên độ trên và nhấp nhô lưng lấy đà.",
                "risk": "Kích thích kém cỏi cho cơ Soleus (chủ yếu sợi chậm bền) và dễ viêm gân Achilles.",
                "fix": "Luôn đếm đủ 1 giây dừng im lặng ở điểm đáy kéo giãn trước mỗi lần nhón lên.",
            }],
        ),
        e(
            "FARMERS_WALK",
            "Xách tạ đi bộ bước nông dân",
            "Farmer's Walk",
            "DUMBBELL",
            ["Mat_Muscle_Traps", "Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Glutes", "Mat_Muscle_Quads", "Mat_Muscle_Calves"],
            ["Mat_Muscle_Shoulders"],
            [
                "Gù vai đổ thân người về phía trước khi tạ nặng",
                "Lắc hông sang hai bên mất ổn định mỗi bước chân (Trendelenburg gait)",
            ],
            {"grip": "Nắm chặt giữa tay cầm tạ nặng", "torso_angle_deg": "Thẳng đứng tự nhiên, ngực mở", "stance": "Bước chân ngắn nhanh, đều nhịp"},
            [
                "Đặt hai tạ đơn/tạ xách nặng hai bên thân, ngồi xổm giữ lưng thẳng (kiểu Deadlift) nắm chặt giữa tay cầm và đứng dậy.",
                "Ép bả vai ra sau – xuống thấp, khóa cứng cơ bụng 360° và mắt nhìn thẳng phía trước.",
            ],
            "Bước chậm kiểm soát · Hít thở nông có kiểm soát (Braced Breathing), giữ hai quả tạ không đập vào đùi.",
            "Liên tục · Duy trì cột sống thẳng trục và vai mở ngang bằng nhau trên mọi bước chân.",
            "Bước tiến · Sải bước ngắn vừa phải với tần suất đều đặn, bám chặt ngón chân xuống sàn.",
            "Đi như đang đội một ly nước trên đầu — không nghiêng vẹo, không chúi vai về trước.",
            [{
                "error": "Gù tròn vai chúi người về trước và lắc hông ngang mạnh theo từng bước.",
                "risk": "Chèn ép cột sống thắt lưng – cổ vai gáy và dễ gây trẹo mắt cá khi bước hụt.",
                "fix": "Giảm nhẹ tạ đủ để giữ lồng ngực mở thẳng, bước ngắn và siết cơ mông nhỡ giữ vững khung chậu.",
            }],
        ),

        # =====================================================================
        # B. 18 BAI CALISTHENICS / BODYWEIGHT MOI
        # =====================================================================
        e(
            "CHEST_DIP",
            "Xà kép nghiêng người cho ngực – tay sau",
            "Chest Dip",
            "BODYWEIGHT",
            ["Mat_Muscle_Chest", "Mat_Muscle_Triceps"],
            ["Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Rụt vai sát mang tai và xòe rộng khuỷu tay sang ngang",
                "Hạ thân quá sâu vượt quá ngưỡng linh hoạt của khớp vai trước",
            ],
            {"torso_angle_deg": "Nghiêng người về trước 20–30°", "arm_angle": "Khuỷu khép ~35–45°", "range_of_motion": "Hạ sâu tới khi vai ngang hoặc hơi thấp hơn khuỷu"},
            [
                "Chống hai tay chắc chắn lên thanh xà kép, đẩy vai hạ thấp xa mang tai (Scapular Depression).",
                "Hơi co nhẹ gối vắt chân ra sau và chủ động nghiêng thân trên về trước ~25° để nhắm vào ngực dưới.",
            ],
            "2.5–3 giây · Hít sâu, hạ thân người xuống từ từ giữ góc nghiêng thân và khuỷu hướng chếch ra sau.",
            "0.5 giây · Dừng nhẹ khi bắp tay trên song song mặt sàn (góc khuỷu ~90°).",
            "1–1.5 giây · Thở ra, đạp mạnh lòng bàn tay xuống thanh xà đẩy thân lên khóa nhẹ ở đỉnh.",
            "Đẩy hai vai rời xa tai suốt cả bài và giữ góc nghiêng ngực ổn định — không lắc chân.",
            [{
                "error": "Dựng thẳng thân, rụt vai lên cổ và xòe rộng khuỷu tay khi hạ quá sâu.",
                "risk": "Kéo căng rách bao khớp vai trước và viêm gân cơ ngực/tay sau.",
                "fix": "Nghiêng nhẹ thân 20–30° về trước, khép khuỷu ~40° và dừng hạ ở góc khuỷu 90°.",
            }],
        ),
        e(
            "TRICEP_BENCH_DIP",
            "Chống đẩy ngược trên ghế cho tay sau",
            "Tricep Bench Dip",
            "BODYWEIGHT",
            ["Mat_Muscle_Triceps"],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Chest"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Đẩy hông trôi ra xa khỏi mép ghế khiến vai xoay trong cực độ",
                "Sụp vai lên cổ và xòe khuỷu sang hai bên",
            ],
            {"hand_width": "Rộng bằng vai trên mép ghế", "torso_angle_deg": "Lưng lướt sát mép ghế thẳng đứng", "range_of_motion": "Gập khuỷu tối đa ~90°"},
            [
                "Đặt hai lòng bàn tay lên mép ghế phẳng rộng bằng vai (các ngón tay hướng về phía trước), duỗi chân ra trước.",
                "Mở ngực kéo vai ra sau – xuống thấp sao cho lưng lướt ngay sát mép ghế.",
            ],
            "2 giây · Hít vào, hạ thẳng hông xuống dọc sát mép ghế cho đến khi bắp tay trên gần song song sàn.",
            "0.5 giây · Dừng tại góc khuỷu 90° (không hạ sâu quá khiến đầu vai chúi nhô ra trước).",
            "1 giây · Thở ra, nhấn mạnh gốc bàn tay đẩy thẳng cánh tay lên siết cơ tam đầu.",
            "Lưng trượt sát mép ghế như có đường ray sau lưng; hông càng xa ghế càng hại khớp vai!",
            [{
                "error": "Trôi hông ra xa ghế về phía trước đồng thời sụp vai vào tai và xòe khuỷu.",
                "risk": "Gây chấn thương chèn ép gân vai trước (Anterior Shoulder Impingement) rất cao.",
                "fix": "Giữ mông sát mép ghế trong cả hai pha và giữ hai cùi chỏ chĩa thẳng về phía sau.",
            }],
        ),
        e(
            "DIAMOND_PUSH_UP",
            "Hít đất hẹp tay hình kim cương",
            "Diamond Push-Up",
            "BODYWEIGHT",
            ["Mat_Muscle_Triceps", "Mat_Muscle_Chest"],
            ["Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Võng sụp thắt lưng xuống sàn do mất gồng cơ bụng",
                "Xòe hai khuỷu tay bè ngang 90 độ tạo áp lực lớn lên cổ tay",
            ],
            {"hand_width": "Hai ngón trỏ & cái tạo hình kim cương hẹp", "arm_angle": "Khuỷu khép gần sườn (~30–45°)", "torso_angle_deg": "Thân thẳng như tấm ván"},
            [
                "Đặt hai bàn tay sát dưới giữa ngực sao cho hai ngón cái và ngón trỏ tạo thành hình thoi (hoặc cách 5–10 cm cho cổ tay dễ chịu).",
                "Siết chặt bụng – mông tạo đường thẳng từ gáy đến gót chân.",
            ],
            "2.5 giây · Hít vào, hạ thấp ngực chạm nhẹ gần bàn tay với khuỷu khép chếch ra sau.",
            "0.5 giây · Giữ thân thẳng cứng, ngực cách tay vài cm không để bụng sụp xuống trước.",
            "1–1.5 giây · Thở ra, đẩy mạnh sàn lên tập trung lực ép từ cơ tam đầu và ngực trong.",
            "Nếu cổ tay bị đau khi khép sát, hãy tách nhẹ hai tay rộng hơn ~5 cm — hiệu quả vào tay sau vẫn tối đa.",
            [{
                "error": "Sụp võng lưng dưới xuống sàn và xòe khuỷu 90° sang ngang.",
                "risk": "Đau mỏi thắt lưng và xoắn căng dây chằng cổ tay – khuỷu tay.",
                "fix": "Siết chặt mông bụng giữ thẳng thân và khép khuỷu góc 30–45° xuôi về hông.",
            }],
        ),
        e(
            "DECLINE_PUSH_UP",
            "Hít đất kê chân trên cao cho ngực trên",
            "Decline Push-Up",
            "BODYWEIGHT",
            ["Mat_Muscle_Chest", "Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Triceps"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Võng hông sụp thắt lưng khi chân đang kê trên bục cao",
                "Xòe rộng khuỷu tay 90 độ ngang vai và rụt vai",
            ],
            {"foot_placement": "Mũi chân đặt vững trên bục cao ~40 cm", "hand_width": "Rộng hơn vai 1.3x", "arm_angle": "Khuỷu khép ~45°"},
            [
                "Đặt hai mũi chân vững lên ghế hoặc bục cao (~35–45 cm), chống hai bàn tay xuống sàn rộng hơn vai.",
                "Gồng cứng cơ bụng và mông giữ toàn bộ thân thành một đường dốc thẳng ổn định.",
            ],
            "2–2.5 giây · Hít vào, hạ ngực trên tiến về phía khoảng giữa hai bàn tay.",
            "0.5 giây · Dừng nhẹ khi ngực trên gần chạm sàn, lưng dưới tuyệt đối phẳng.",
            "1–1.5 giây · Thở ra, đạp sàn đẩy thẳng thân lên siết cơ ngực trên và vai trước.",
            "Gồng cơ bụng mạnh hơn hít đất thường vì trọng lực ở góc dốc dễ kéo thắt lưng võng xuống.",
            [{
                "error": "Để vùng hông và thắt lưng võng chùng xuống thấp khi hạ ngực và xòe khuỷu 90°.",
                "risk": "Chèn ép cột sống thắt lưng và gây áp lực lên mỏm cùng khớp vai.",
                "fix": "Hơi hạ thấp độ cao bục nếu lõi yếu, siết cứng bụng – mông và khép khuỷu ~45°.",
            }],
        ),
        e(
            "PIKE_PUSH_UP",
            "Hít đất chữ V ngược cho vai",
            "Pike Push-Up",
            "BODYWEIGHT",
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Triceps"],
            ["Mat_Muscle_Traps", "Mat_Muscle_Chest"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Hạ đầu thẳng xuống giữa hai bàn tay thay vì chúi ra trước tạo đỉnh tam giác",
                "Xòe rộng khuỷu tay sang ngang biến thành động tác chống đẩy ngực",
            ],
            {"torso_angle_deg": "Gập hông cao thành chữ V ngược (Pike)", "hand_width": "Rộng bằng vai", "range_of_motion": "Trán hướng về trước mũi tay 15–20 cm"},
            [
                "Bắt đầu từ tư thế chữ V ngược (Downward Dog), nhón nhẹ gót chân đẩy hông lên cao tối đa.",
                "Đặt bàn tay rộng bằng vai, mở rộng các ngón tay bám sàn, dồn trọng tâm lên hai vai.",
            ],
            "2.5 giây · Hít vào, khép nhẹ khuỷu ra sau và hạ đỉnh đầu chếch về phía trước hai bàn tay tạo hình tam giác đều.",
            "0.5 giây · Chạm nhẹ (hoặc cách 2 cm) trán về phía trước đường nối hai bàn tay.",
            "1–1.5 giây · Thở ra, đẩy mạnh thân chếch lên và lùi lại tư thế chữ V ban đầu.",
            "Điểm đặt trán và hai bàn tay phải tạo thành 3 đỉnh của một tam giác cân!",
            [{
                "error": "Hạ trán xuống ngay giữa đường nối hai bàn tay và xòe bè khuỷu sang hai bên.",
                "risk": "Chèn ép cổ vai và mất hoàn toàn góc đòn bẩy vào cơ Delta trước – giữa.",
                "fix": "Chúi vai tiến nhẹ về trước khi hạ xuống để cẳng tay luôn thẳng đứng vuông góc sàn.",
            }],
        ),
        e(
            "ARCHER_PUSH_UP",
            "Hít đất một bên tay kiểu cung thủ",
            "Archer Push-Up",
            "BODYWEIGHT",
            ["Mat_Muscle_Chest", "Mat_Muscle_Triceps"],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Back_Lats"],
            [
                "Xoay vặn lệch hông sang bên khi dồn tải lên một tay",
                "Võng sụp thắt lưng hoặc chùng hẳn cánh tay duỗi trợ lực",
            ],
            {"hand_width": "Rộng gấp 1.8–2x vai, mũi tay hơi xoay ngoài", "torso_angle_deg": "Thân thẳng song song sàn, không xoay hông", "range_of_motion": "Hạ ngực hướng sát tay trụ"},
            [
                "Chống hai bàn tay rộng gấp đôi vai (xoay mũi tay hơi chếch ra ngoài 45°), siết bụng mông khóa khung chậu.",
                "Giữ một tay làm tay trụ chính và tay còn lại duỗi thẳng sang ngang làm tay phụ giữ thăng bằng.",
            ],
            "2.5 giây · Hít vào, hạ ngực tiến sát về phía bàn tay trụ trong khi cánh tay còn lại duỗi trượt thẳng sang bên.",
            "0.5 giây · Dừng nhẹ ở đáy với thân người vẫn giữ song song mặt sàn (hông không nghiêng xoay).",
            "1.5 giây · Thở ra, nhấn mạnh tay trụ đẩy thẳng thân trở về trung tâm (rồi đổi bên).",
            "Giữ hai hông song song mặt sàn như có thanh thăng bằng trên thắt lưng.",
            [{
                "error": "Xoay vặn hông lệch hẳn sang một bên và sụp võng thắt lưng xuống thảm.",
                "risk": "Tạo mô-men xoắn lên cột sống thắt lưng và vai trụ khi gánh ~75% trọng lượng.",
                "fix": "Tách hai chân rộng bằng vai để khóa chống xoay hông và gồng chặt bụng suốt pha hạ.",
            }],
        ),
        e(
            "CHIN_UP",
            "Hít xà đơn nắm ngửa lòng bàn tay",
            "Chin-Up",
            "BODYWEIGHT",
            ["Mat_Muscle_Back_Lats", "Mat_Muscle_Biceps"],
            ["Mat_Muscle_Traps", "Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Shoulders"],
            [
                "Đạp chân vung người lấy đà (Kipping) thay vì kéo bằng cơ lưng – tay",
                "Chỉ kéo nửa biên độ (chưa đưa cằm vượt qua thanh xà)",
            ],
            {"grip": "Nắm ngửa lòng bàn tay hướng vào mặt (Supinated)", "hand_width": "Rộng bằng vai", "range_of_motion": "Kéo cằm vượt thanh xà, hạ duỗi thẳng tay"},
            [
                "Nắm thanh xà bằng lòng bàn tay hướng về phía mặt, khoảng cách rộng bằng đúng vai.",
                "Siết nhẹ bụng duỗi chân chếch nhẹ về trước (Hollow Body), nhấn bả vai xuống khỏi tai.",
            ],
            "2.5–3 giây · Hít vào, hạ thân người xuống từ từ có kiểm soát tới khi hai tay gần duỗi thẳng hoàn toàn.",
            "0.5 giây · Giữ cằm vượt qua xà với bả vai ép xuống sau (ngực hướng xà).",
            "1–1.5 giây · Thở ra dứt khoát, kéo hai khuỷu tay hướng xuống hông đưa ngực tiến lên chạm xà.",
            "Nắm ngửa tay giúp cơ tay trước trợ lực cực tốt — tận dụng để đi ĐỦ BIÊN ĐỘ từ đáy lên đỉnh!",
            [{
                "error": "Vung gối đạp chân lấy đà và dừng kéo nửa đường ở ngang trán.",
                "risk": "Lãng phí biên độ co giãn cơ xô/nhị đầu và dễ gây giật căng gân khuỷu tay.",
                "fix": "Khép hai chân giữ thẳng hơi chếch trước và hạ – kéo hết tầm có kiểm soát.",
            }],
        ),
        e(
            "INVERTED_ROW",
            "Kéo xà thấp nằm ngửa cho lưng giữa",
            "Inverted Row",
            "BODYWEIGHT",
            ["Mat_Muscle_Back_Lats", "Mat_Muscle_Traps"],
            ["Mat_Muscle_Biceps", "Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Glutes"],
            [
                "Sụp võng hông xuống thấp khiến thân người gãy khúc khi kéo",
                "Không kéo hết biên độ tới gần chạm thanh xà mà gập cổ rướn cằm",
            ],
            {"rack_height": "Thanh xà đặt ngang hông (~90 cm)", "grip": "Rộng hơn vai, lòng bàn tay úp", "torso_angle_deg": "Gót chân tỳ sàn, thân thẳng tắp"},
            [
                "Đặt thanh xà ngang tầm hông (~90 cm), nằm ngửa dưới xà nắm thanh rộng hơn vai với gót chân tỳ vững xuống sàn.",
                "Siết chặt cơ mông và bụng nâng cả thân thành một đường thẳng chéo tăm tắp từ vai đến gót chân.",
            ],
            "2–2.5 giây · Hít vào, hạ chậm thân xuống tới khi hai cánh tay duỗi thẳng và bả vai mở nhẹ.",
            "0.5–1 giây · Chạm nhẹ phần ngực dưới sát thanh xà, ép chặt hai xương bả vai vào nhau.",
            "1–1.5 giây · Thở ra, kéo khuỷu tay hướng về phía sàn đưa ngực tiến sát thanh xà.",
            "Giữ thân cứng như tấm ván — đừng rướn cổ về phía thanh xà mà hãy kéo ngực lên chạm xà!",
            [{
                "error": "Hạ võng hông sụp xuống gần sàn và kéo nửa vời rướn cổ thay ngực.",
                "risk": "Mất tác dụng kích thích cơ lưng giữa/trám và gây mỏi cổ.",
                "fix": "Nếu chưa kéo nổi toàn thân thẳng, hãy co gối đặt bàn chân phẳng lên sàn để giảm tải.",
            }],
        ),
        e(
            "MUSCLE_UP",
            "Vượt xà đơn toàn thân",
            "Bar Muscle-Up",
            "BODYWEIGHT",
            ["Mat_Muscle_Back_Lats", "Mat_Muscle_Chest", "Mat_Muscle_Triceps"],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core", "Mat_Muscle_Biceps"],
            ["Mat_Muscle_Traps"],
            [
                "Kéo lệch từng tay lên trước ('Chicken Wing') tạo lực xoắn khớp vai cực lớn",
                "Vung đạp chân mất kiểm soát gây đập ngực vào xà",
            ],
            {"grip": "Nắm ngón cái bọc kín (hoặc False Grip nhẹ)", "hand_width": "Rộng hơn vai chút", "range_of_motion": "Kéo ngực bùng nổ + chuyển cổ tay (Transition) + Dip"},
            [
                "Treo người trên xà đơn cao với hai tay nắm úp rộng hơn vai một chút, thân gồng nhẹ Hollow Body.",
                "Phát động một nhịp kéo chữ C bùng nổ đưa hông và ngực vòng quanh thanh xà thay vì kéo thẳng đứng đụng xà.",
            ],
            "2.5 giây · Hít sâu, hạ chậm qua pha xà kép xuống lại pha treo tay có kiểm soát.",
            "0.3 giây · Thời khắc chuyển cổ tay (Transition) thật nhanh gập ngực lên phía trên thanh xà.",
            "1 giây · Kéo bùng nổ đưa ngực trên qua xà rồi đạp mạnh tay sau đẩy thẳng người lên trên xà.",
            "Kéo thanh xà hướng về BỤNG DƯỚI chứ không kéo thẳng vào cằm — và hai tay phải qua xà CÙNG MỘT LÚC!",
            [{
                "error": "Lên lệch một vai trước (Chicken Wing) và vung chân Kipping quá mạnh.",
                "risk": "Nguy cơ rách sụn viền khớp vai (SLAP Tear) và đứt dây chằng vai khi dồn 100% tải lên một bên.",
                "fix": "Luyện thuần thục Chest-to-Bar Pull-up và Straight Bar Dip trước khi chuyển qua Muscle-Up hai tay đồng bộ.",
            }],
        ),
        e(
            "BODYWEIGHT_SQUAT",
            "Squat không tạ đúng chuẩn",
            "Bodyweight Squat",
            "BODYWEIGHT",
            ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Hamstrings"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Chụm hai đầu gối vào trong (Knee Valgus) khi hạ hoặc đứng lên",
                "Nhón gót chân lên khỏi sàn và gù tròn lưng trên",
            ],
            {"stance": "Rộng bằng vai, mũi chân mở 15–20°", "arm_angle": "Hai tay đưa thẳng trước ngực giữ thăng bằng", "range_of_motion": "Đùi song song hoặc sâu hơn sàn"},
            [
                "Đứng hai chân rộng bằng vai, mũi chân xoay nhẹ ra ngoài 15–20°, hai tay thả lỏng.",
                "Gồng nhẹ cơ bụng giữ ngực mở thẳng, đồng thời đưa hai tay ra trước mặt khi hạ người.",
            ],
            "2–2.5 giây · Hít sâu, đẩy hông ra sau và gập gối ngồi xuống sâu tối thiểu ngang tầm song song sàn.",
            "0.5 giây · Giữ hai gót chân dán sát mặt đất, đầu gối mở hướng theo mũi bàn chân.",
            "1 giây · Thở ra, đạp cả lòng bàn chân đứng thẳng dậy siết nhẹ cơ mông ở đỉnh.",
            "Phân bổ lực đều lên 3 điểm lòng bàn chân: gót chân, ụ ngón cái và ụ ngón út.",
            [{
                "error": "Hai gối chụm vào trong (Knee Valgus), nhón gót và gù tròn lưng.",
                "risk": "Gây căng dây chằng chéo khớp gối và hình thành thói quen sai khi chuyển sang tạ nặng.",
                "fix": "Mở gối chủ động sang hai bên và cải thiện độ dẻo cổ chân nếu gót bị nhấc.",
            }],
        ),
        e(
            "PISTOL_SQUAT",
            "Squat một chân thăng bằng",
            "Pistol Squat",
            "BODYWEIGHT",
            ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Hamstrings", "Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Calves"],
            [
                "Nhón gót chân trụ lên khỏi sàn do cứng cổ chân",
                "Đầu gối chân trụ đổ sụp vào trong và thả rơi chân duỗi chạm sàn",
            ],
            {"stance": "Một chân trụ phẳng sàn, chân kia duỗi thẳng ra trước", "arm_angle": "Hai tay duỗi thẳng về trước làm đối trọng", "range_of_motion": "Ngồi sâu hết tầm chạm bắp chân trụ"},
            [
                "Đứng vững trên một chân trụ (mũi chân hướng thẳng), nhấc chân còn lại duỗi thẳng về phía trước song song mặt đất.",
                "Đưa cả hai cánh tay duỗi thẳng ra trước mặt làm đối trọng giữ trọng tâm không ngã về sau.",
            ],
            "2.5–3 giây · Hít sâu, đẩy hông chân trụ ra sau và hạ chậm người xuống sâu nhất có thể (chân duỗi không chạm sàn).",
            "0.5 giây · Giữ thăng bằng tại điểm đáy với gót chân trụ vẫn dán phẳng dưới sàn.",
            "1.5 giây · Thở ra mạnh mẽ, đạp dứt khoát qua giữa bàn chân trụ đứng thẳng người lên.",
            "Khóa thẳng gối và cổ chân của chân đưa về trước để gập hông gọn nhẹ, không va xuống sàn.",
            [{
                "error": "Gối chân trụ chụm vào trong, nhón gót chân trụ và thả chân duỗi rơi xuống sàn.",
                "risk": "Quá tải dây chằng chéo trước (ACL) và gân bánh chè do toàn bộ trọng lượng dồn lên 1 gối.",
                "fix": "Luyện tập hạ lên ghế/hộp (Box Pistol) trước và hướng gối chân trụ thẳng theo mũi chân.",
            }],
        ),
        e(
            "GLUTE_BRIDGE",
            "Nằm ngửa nâng hông siết mông",
            "Glute Bridge",
            "BODYWEIGHT",
            ["Mat_Muscle_Glutes"],
            ["Mat_Muscle_Hamstrings", "Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Quads"],
            [
                "Ưỡn võng quá mức thắt lưng ở đỉnh cao nhất (Lumbar Hyperextension)",
                "Đặt bàn chân quá xa hoặc quá gần làm chuột rút đùi sau / gân gối",
            ],
            {"foot_placement": "Đặt gót chân cách mông ~1 bàn chân, ống đồng thẳng đứng ở đỉnh", "stance": "Rộng bằng hông", "torso_angle_deg": "Vai và đầu dán chặt thảm"},
            [
                "Nằm ngửa trên thảm gập hai gối đặt bàn chân rộng bằng hông sao cho khi đẩy hông lên, ống đồng thẳng đứng vuông góc sàn.",
                "Hai cánh tay úp sát thảm hai bên hông, siết nhẹ bụng trước khi đẩy.",
            ],
            "2 giây · Hít vào, hạ chậm mông xuống gần chạm nhẹ thảm (hoặc chạm nhẹ rồi lên tiếp).",
            "1 giây · Giữ tại đỉnh đường thẳng từ Gối – Hông – Vai, siết chặt hai bên mông.",
            "1 giây · Thở ra, đạp gót chân nâng xương chậu lên cao đồng thời hơi cuộn nhẹ xương cụt lên trên.",
            "Ngừng đẩy ngay khi Hông – Vai – Gối thành 1 đường thẳng; đẩy cao hơn chỉ là bẻ cong thắt lưng!",
            [{
                "error": "Cố đẩy bụng vọt lên cao tạo võng thắt lưng quá mức (Hyperlordosis) ở đỉnh.",
                "risk": "Gây đau thắt lưng sau tập và làm cơ dựng lưng gánh tải thay cơ mông.",
                "fix": "Khóa chặt khung sườn hướng về xương chậu (Ribs Down) và dồn lực siết vào mông.",
            }],
        ),
        e(
            "NORDIC_HAMSTRING_CURL",
            "Gập người hạ chậm cho đùi sau kiểu Nordic",
            "Nordic Hamstring Curl",
            "BODYWEIGHT",
            ["Mat_Muscle_Hamstrings"],
            ["Mat_Muscle_Glutes", "Mat_Muscle_Calves"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Gập gãy tại khớp hông (Hip Flexion Piking) đưa mông lùi ra sau",
                "Thả rơi tự do quá nhanh mất kiểm soát pha ly tâm",
            ],
            {"foot_placement": "Cổ chân chèn cố định chắc sau đệm/thanh giữ", "knee_bend": "Quỳ trên đệm êm, gập gối 90° lúc đầu", "torso_angle_deg": "Giữ thẳng từ gối đến vai suốt đường hạ"},
            [
                "Quỳ hai gối trên đệm êm và chèn cố định chắc cổ chân dưới thanh giữ hoặc nhờ bạn tập giữ chặt.",
                "Siết chặt hoàn toàn cơ mông và bụng sao cho từ Đầu gối – Hông – Vai tạo thành một khối thẳng đứng.",
            ],
            "3–4 giây · Hít sâu, dùng đùi sau ghìm giữ hãm phanh cho thân người đổ thẳng từ từ xuống thảm (không gập hông).",
            "0.3 giây · Dùng hai tay chống nhẹ xuống thảm đón thân người ở điểm sát sàn nhất.",
            "1.5 giây · Thở ra, dùng lực bật nhẹ từ tay kết hợp kéo bằng đùi sau để thu người thẳng về vị trí ban đầu.",
            "Bí quyết bài Nordic nằm ở PHA HẠ CHẬM — không cho phép gập mông chổng lên trời!",
            [{
                "error": "Gập gập khớp hông đẩy mông ra sau (Piking) khiến lưng gãy khúc khi hạ người.",
                "risk": "Loại bỏ hoàn toàn sức căng ly tâm tối đa lên bắp đùi sau (mất lợi ích phòng ngừa rách cơ).",
                "fix": "Siết cứng cơ mông hết mức suốt đường đi để giữ hông mở thẳng 180°.",
            }],
        ),
        e(
            "WALL_SIT",
            "Dựa tường giữ tấn vuông góc",
            "Wall Sit",
            "BODYWEIGHT",
            ["Mat_Muscle_Quads"],
            ["Mat_Muscle_Glutes", "Mat_Muscle_Calves"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Ngồi trượt quá cao không đạt góc gối 90 độ làm mất tải",
                "Để đầu gối chụm vào trong và tỳ hai tay ấn mạnh lên đùi trợ lực",
            ],
            {"torso_angle_deg": "Toàn bộ lưng & sau đầu dán sát tường", "knee_bend": "Góc gối 90° (đùi song song sàn)", "arm_angle": "Thả lỏng tay bên hông hoặc khoanh trước ngực"},
            [
                "Áp sát toàn bộ lưng từ vai xuống thắt lưng vào mặt tường phẳng, bước hai chân ra trước cách tường ~60 cm.",
                "Trượt lưng xuống đến khi khớp hông và đầu gối đều gập đúng góc 90° (ống đồng thẳng đứng vuông góc sàn).",
            ],
            "Vào thế 2 giây · Hạ từ từ theo mặt tường tới đúng góc vuông 90° rồi ổn định nhịp thở.",
            "Giữ tĩnh 30–60 giây · Giữ đều đặn nhịp hít thở sâu bằng bụng, hai gối thẳng hàng mũi chân.",
            "Thoát thế 1.5 giây · Thở ra, đạp bàn chân trượt đứng dậy dọc theo tường.",
            "Không đặt tay chống lên đùi — hãy thả lỏng tay buông thõng hai bên hoặc giơ ngang trước ngực!",
            [{
                "error": "Ngồi quá cao nửa vời, chụm hai đầu gối vào trong và tỳ tay ấn mạnh lên đùi.",
                "risk": "Giảm áp lực rèn sức bền cơ đùi trước và tạo tải lệch lên sụn bánh chè.",
                "fix": "Canh đùi song song sàn chuẩn 90°, mở nhẹ gối theo mũi chân và thả rời tay khỏi đùi.",
            }],
        ),
        e(
            "SIDE_PLANK",
            "Chống khuỷu tay nghiêng một bên giữ thẳng người",
            "Forearm Side Plank",
            "BODYWEIGHT",
            ["Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Back_Lats"],
            [
                "Sụp hông xệ thấp xuống gần sàn mất đường thẳng cột sống",
                "Xoay đổ vai trên sấp về phía trước mặt thảm",
            ],
            {"elbow_position": "Khuỷu tay đặt thẳng ngay dưới khớp vai", "foot_placement": "Hai chân xếp chồng hoặc so le giữ thăng bằng", "torso_angle_deg": "Thân nằm trên một mặt phẳng nghiêng"},
            [
                "Nằm nghiêng một bên trên thảm, đặt cẳng tay trụ vuông góc với thân sao cho khuỷu nằm thẳng dưới vai.",
                "Xếp hai bàn chân chồng lên nhau (hoặc đặt chân trên trước chân dưới cho dễ giữ thăng bằng).",
            ],
            "Vào thế · Nâng đẩy hông rời sàn tạo đường thẳng nghiêng từ đầu qua hông tới gót chân.",
            "Giữ tĩnh 25–45 giây · Thở đều giữ chặt cơ liên sườn (Obliques) và mông nhỡ bên dưới đẩy hông cao.",
            "Hạ thế 1 giây · Hạ nhẹ hông về thảm không thả rơi tự do, rồi đổi bên.",
            "Tưởng tượng có một dây kéo nâng phần hông sát thảm của bạn hướng thẳng lên trần!",
            [{
                "error": "Sụp xệ hông gần chạm thảm và xoay úp vai trên về phía trước.",
                "risk": "Chèn ép bao khớp vai trụ và gây mỏi lệch vùng thắt lưng.",
                "fix": "Đẩy mạnh khuỷu tay xuống sàn để khóa bả vai, mở rộng ngực hướng ngang và nâng cao hông.",
            }],
        ),
        e(
            "HOLLOW_BODY_HOLD",
            "Nằm ngửa giữ thân cong hình thuyền",
            "Hollow Body Hold",
            "BODYWEIGHT",
            ["Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Quads"],
            ["Mat_Muscle_Shoulders"],
            [
                "Võng hở vùng thắt lưng khỏi mặt thảm (Lumbar Hyperlordosis)",
                "Hạ vai rơi xuống thảm làm gãy độ căng của cơ bụng thẳng",
            ],
            {"torso_angle_deg": "Thắt lưng dán chặt hoàn toàn xuống thảm", "arm_angle": "Hai tay vươn dài sát tai về sau", "range_of_motion": "Vai & chân nhấc nhẹ ~15–25 cm khỏi sàn"},
            [
                "Nằm ngửa trên thảm, nhấn chặt phần thắt lưng xuống sàn (Posterior Pelvic Tilt) sao cho không luồn được bàn tay qua lưng dưới.",
                "Cuộn nâng hai bả vai khỏi thảm, vươn thẳng hai tay qua đầu và duỗi hai chân khép sát nhấc khỏi sàn.",
            ],
            "Điều chỉnh · Nếu thấy thắt lưng bắt đầu nhổm hở khỏi thảm, hãy nâng chân cao lên một chút (~45°).",
            "Giữ tĩnh 20–40 giây · Duy trì hít thở ngắn có kiểm soát giữ chặt bụng như sắp chịu một cú đấm.",
            "Thu thế · Co gối thu tay từ từ về nghỉ tránh bung bật cột sống.",
            "Quy tắc vàng: Thắt lưng PHẢI DÍNH CHẶT mặt thảm! Thắt lưng vừa hở lên nghĩa là đã quá sức.",
            [{
                "error": "Võng hở thắt lưng khỏi mặt thảm và hạ hai vai nằm bệt xuống sàn.",
                "risk": "Gây căng đau lưng dưới do cơ gập hông Psoas kéo cong cột sống thắt lưng.",
                "fix": "Co nhẹ một gối hoặc nâng góc chân cao hơn (45°) để giữ phần lưng dưới luôn áp chặt thảm.",
            }],
        ),
        e(
            "L_SIT_HOLD",
            "Chống tay nâng chân vuông góc chữ L",
            "L-Sit Hold",
            "BODYWEIGHT",
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Quads"],
            ["Mat_Muscle_Triceps", "Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Back_Lats"],
            [
                "Rụt vai sát mang tai khi chống lực nâng toàn thân",
                "Chùng gập gối hoặc để gót chân rơi thõng xuống dưới phương ngang",
            ],
            {"hand_width": "Chống hai tay trên xà mini (Parallettes) rộng bằng vai", "arm_angle": "Khóa thẳng khuỷu, nhấn vai hạ xuống", "range_of_motion": "Hai chân duỗi thẳng song song sàn 90°"},
            [
                "Nắm chắc hai tay lên xà thấp hoặc chống sát sàn hai bên hông, khóa thẳng cứng khớp khuỷu.",
                "Đẩy mạnh vai xuống thấp rời xa tai (Scapular Depression), gồng bụng – đùi trước.",
            ],
            "Thu thế · Hạ chậm hai chân xuống sàn trước khi chùng khuỷu nghỉ ngơi.",
            "Giữ tĩnh 10–30 giây · Siết cứng cơ đùi trước giữ gối thẳng tắp và mũi chân duỗi nhọn tạo chữ L 90°.",
            "Vào thế · Nhấn mạnh vai xuống nâng mông ra sau nhẹ và kéo thẳng hai chân lên song song mặt đất.",
            "Đẩy thân người CAO lên xa mặt sàn bằng cách dìm bả vai xuống hết cỡ — đừng để cổ rụt vào giữa hai vai!",
            [{
                "error": "Sụp vai rụt cổ vào giữa hai vai và chùng gối hạ rơi chân xuống dưới phương ngang.",
                "risk": "Căng quá mức cơ thang cổ trên và gãy thế thăng bằng đòn bẩy.",
                "fix": "Nếu chưa duỗi thẳng hai chân nổi, tập biến thể Tuck L-Sit (co gối gọn vào ngực) trước.",
            }],
        ),
        e(
            "SUPERMAN_BACK_EXTENSION",
            "Nằm sấp nâng ngực và chân kiểu Siêu nhân",
            "Superman Back Extension",
            "BODYWEIGHT",
            ["Mat_Muscle_Glutes", "Mat_Muscle_Hamstrings", "Mat_Muscle_Back_Lats"],
            ["Mat_Muscle_Traps", "Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Giật ngửa mạnh quá mức cột sống cổ và thắt lưng lên quá cao",
                "Ngẩng gập gáy nhìn lên trần gây chèn ép đốt sống cổ",
            ],
            {"torso_angle_deg": "Nằm sấp, mắt nhìn thẳng xuống mặt thảm", "arm_angle": "Hai tay vươn thẳng về phía trước chữ Y", "range_of_motion": "Nâng nhẹ êm ~15–20° vừa tầm siết mông"},
            [
                "Nằm sấp hoàn toàn trên thảm, duỗi thẳng hai tay về trước tạo chữ Y nhẹ và hai chân duỗi thẳng sau.",
                "Giữ đầu cổ thẳng hàng tự nhiên, mắt nhìn xuống ngay phía trước thảm.",
            ],
            "2 giây · Hít vào, hạ êm ái ngực, tay và chân trở lại chạm nhẹ thảm.",
            "1–1.5 giây · Giữ tại đỉnh nâng êm vừa phải (~15–20°), siết chặt hai bên mông và cơ dựng lưng.",
            "1.5 giây · Thở ra, vươn dài tay và mũi chân đồng thời nhấc nhẹ ngực – đùi khỏi mặt thảm.",
            "Vươn DÀI ra hai đầu trước khi nâng LÊN — không phải uốn gập lưng thật cao như con cá!",
            [{
                "error": "Uốn giật quá mức đốt sống thắt lưng (+42°) và ngửa gập cổ lên cao đột ngột.",
                "risk": "Chèn ép diện khớp sau đốt sống thắt lưng (Facet Joint Compression) và đau mỏi cổ.",
                "fix": "Chỉ nâng ngực và đùi cao cách thảm ~10–15 cm vừa đủ cảm nhận cơ mông và lưng dưới siết êm.",
            }],
        ),

        # =====================================================================
        # C. 18 BAI CORE (6) + BAND (2) + CARDIO/HIIT (10) MOI
        # =====================================================================
        e(
            "AB_WHEEL_ROLLOUT",
            "Lăn bánh xe cơ bụng",
            "Ab Wheel Rollout",
            "BODYWEIGHT",
            ["Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Back_Lats", "Mat_Muscle_Shoulders", "Mat_Muscle_Triceps"],
            ["Mat_Muscle_Glutes"],
            [
                "Sụp võng thắt lưng xuống sàn ở điểm lăn xa nhất",
                "Chổng mông lùi ra sau quá nhiều trước khi lăn khiến bụng mất căng",
            ],
            {"knee_bend": "Quỳ trên đệm êm, giữ đùi hơi nghiêng tới", "arm_angle": "Cánh tay duỗi thẳng khóa nhẹ bả vai", "range_of_motion": "Chỉ lăn xa tới điểm lưng vẫn phẳng/cuộn nhẹ"},
            [
                "Quỳ hai gối trên đệm êm, hai tay nắm chắc trục bánh xe đặt thẳng dưới vai.",
                "Cuộn nhẹ xương chậu (Posterior Pelvic Tilt — như con mèo giận dữ) khóa cứng cơ bụng trước khi lăn.",
            ],
            "2.5–3 giây · Hít sâu vào bụng, đẩy hông và tay tiến đồng bộ về trước lăn bánh xe ra xa tới điểm kiểm soát được.",
            "0.5 giây · Giữ bụng cứng như đá tại điểm duỗi xa nhất — tuyệt đối không để hông sụp xuống.",
            "1.5 giây · Thở ra, siết mạnh cơ bụng kết hợp nhấn cơ xô kéo bánh xe thu người về.",
            "Chuyển động xuất phát từ khớp vai và hông CÙNG LÚC — chỉ cần lưng dưới bắt đầu võng là phải dừng ngay!",
            [{
                "error": "Mất cuộn xương chậu làm thắt lưng võng sụp mạnh xuống sàn ở điểm duỗi xa nhất.",
                "risk": "Gây chấn thương cấp tính thắt lưng dưới (Lumbar Hyperextension Strain).",
                "fix": "Giới hạn biên độ lăn (tập trước tường chặn) cho đến khi lõi đủ khỏe giữ cuộn hông suốt rep.",
            }],
        ),
        e(
            "DEAD_BUG",
            "Nằm ngửa duỗi chéo tay chân kiểu Con Bọ",
            "Dead Bug",
            "BODYWEIGHT",
            ["Mat_Muscle_Abs_Core"],
            [],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Quads"],
            [
                "Để thắt lưng cong hở khỏi mặt thảm khi hạ tay và chân đối xứng",
                "Duỗi vội quá nhanh bỏ qua kiểm soát hít thở siết lõi",
            ],
            {"torso_angle_deg": "Thắt lưng ép chặt dính xuống mặt thảm", "knee_bend": "Hông & gối gập 90° (Tabletop)", "arm_angle": "Hai tay giơ thẳng đứng hướng trần"},
            [
                "Nằm ngửa trên thảm, nâng hai chân co gối 90° ngay trên hông và giơ hai cánh tay thẳng đứng hướng trần.",
                "Nhấn mạnh phần thắt lưng dán sát mặt thảm không chừa bất kỳ khe hở nào.",
            ],
            "2.5 giây · Thở ra chậm rãi đồng thời duỗi một chân gần sát sàn và hạ cánh tay phía đối diện qua đầu.",
            "0.5 giây · Giữ chân cách sàn vài cm mà lưng dưới vẫn hoàn toàn phẳng sát thảm.",
            "1.5 giây · Hít vào đều đặn, thu tay và chân quay trở về vị trí 90° ban đầu rồi đổi bên.",
            "Chuyển động tay chân thật CHẬM — thử thách thực sự là giữ thắt lưng bất động trên mặt sàn.",
            [{
                "error": "Hở cong vồng thắt lưng khỏi mặt thảm (+4–5 cm) khi hạ chân xuống thấp.",
                "risk": "Cơ gập hông cướp hoàn toàn lực của cơ lõi ngang (TVA) và gây mỏi thắt lưng.",
                "fix": "Chỉ hạ chân cao ~30–45° ở những tuần đầu nếu thấy lưng dưới bắt đầu nhấc khỏi thảm.",
            }],
        ),
        e(
            "BIRD_DOG",
            "Quỳ chống tay duỗi chéo tay chân",
            "Bird Dog",
            "BODYWEIGHT",
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Back_Lats", "Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Hamstrings"],
            [
                "Đá chân lên quá cao quá thân người làm võng sụp thắt lưng",
                "Xoay lệch mở hông sang một bên làm mất trục thăng bằng cột sống",
            ],
            {"hand_width": "Tay đặt thẳng dưới vai, gối thẳng dưới hông", "torso_angle_deg": "Lưng phẳng tự nhiên song song mặt sàn", "range_of_motion": "Tay & chân duỗi ngang thân (không đá cao quá hông)"},
            [
                "Chống tứ chi trên thảm: cổ tay nằm thẳng dưới vai, đầu gối nằm thẳng dưới hông, lưng phẳng tự nhiên.",
                "Gồng nhẹ cơ lõi 360° sao cho có thể đặt một cốc nước thăng bằng trên thắt lưng.",
            ],
            "2 giây · Hít vào, thu tay và chân chạm nhẹ hướng vào nhau dưới bụng (hoặc về thảm) giữ lưng êm.",
            "1 giây · Giữ tĩnh ở đỉnh với tay – lưng – chân tạo đúng một đường thẳng ngang, gót chân đạp thẳng về sau.",
            "1.5 giây · Thở ra, vươn dài cánh tay phải về trước đồng thời đạp thẳng chân trái ngang tầm hông.",
            "Hãy nghĩ ĐẠP GÓT CHÂN RA TƯỜNG SAU chứ đừng đá bổng chân lên trần nhà!",
            [{
                "error": "Đá chân quá cao lên trần khiến lưng dưới bị võng và hông bị lật xoay sang bên.",
                "risk": "Gây chèn ép khớp cột sống thắt lưng và mất giá trị ổn định cột sống.",
                "fix": "Hướng mũi chân xuống mặt sàn và ngừng nâng ngay khi chân song song mặt đất.",
            }],
        ),
        e(
            "RUSSIAN_TWIST",
            "Ngồi vặn mình chéo cơ liên sườn",
            "Russian Twist",
            "BODYWEIGHT",
            ["Mat_Muscle_Abs_Core"],
            [],
            ["Mat_Muscle_Quads", "Mat_Muscle_Shoulders"],
            [
                "Gù tròn cong hẳn thắt lưng thay vì giữ ngực mở thẳng nghiêng 45°",
                "Chỉ vung hai bàn tay qua lại nhanh mà không xoay phần lồng ngực – vai",
            ],
            {"torso_angle_deg": "Ngả lưng thẳng ~45° khỏi sàn", "knee_bend": "Gập gối, gót đặt sàn hoặc nhấc nhẹ", "range_of_motion": "Xoay trọn hai vai & lồng ngực sang hai bên"},
            [
                "Ngồi trên thảm gập nhẹ gối, mở ngực giữ lưng phẳng rồi ngả thân người ra sau khoảng 45° cho đến khi cơ bụng căng lên.",
                "Chắp hai tay trước ngực (nhấc nhẹ gót chân nếu lõi đã khỏe, hoặc giữ gót chạm nhẹ sàn để giữ lưng phẳng).",
            ],
            "Xoay liên tục 1.5s/bên · Giữ hông và đầu gối đứng yên tuyệt đối khi xoay thân sang bên kia.",
            "0.3 giây · Siết nhẹ cơ liên sườn ở biên độ xoay hai bên khi vai quay ~45°.",
            "Thở ra đều theo nhịp · Xoay CẢ LỒNG NGỰC VÀ HAI VAI hướng sang trái rồi sang phải.",
            "Mắt nhìn theo hướng xoay của tay trước ngực — tay chỉ đi theo vai chứ không vung vẩy độc lập!",
            [{
                "error": "Cong tròn gù lưng dưới và chỉ vẩy tay sang ngang mà vai không xoay.",
                "risk": "Tạo lực xoắn nén trực tiếp lên đĩa đệm cột sống thắt lưng khi đang ngồi gù.",
                "fix": "Đặt hai gót chân chạm nhẹ sàn để giữ ngực mở thẳng lưng trước khi thêm mức tạ hay tốc độ.",
            }],
        ),
        e(
            "BICYCLE_CRUNCH",
            "Nằm gập bụng đạp xe xoay vai",
            "Bicycle Crunch",
            "BODYWEIGHT",
            ["Mat_Muscle_Abs_Core"],
            [],
            ["Mat_Muscle_Quads"],
            [
                "Dùng hai tay kéo gập giật mạnh cổ về trước gây đau đốt sống cổ",
                "Khép hai khuỷu tay sát mặt thay vì xoay trọn vai hướng về gối chéo",
            ],
            {"torso_angle_deg": "Thắt lưng dán chặt xuống thảm", "arm_angle": "Ngón tay chạm hờ thái dương, khuỷu mở rộng", "range_of_motion": "Xoay vai hướng về phía gối đối diện"},
            [
                "Nằm ngửa nhấn chặt thắt lưng xuống thảm, đặt nhẹ các đầu ngón tay sau thái dương (tuyệt đối không đan kéo gáy).",
                "Nâng nhẹ hai bả vai rời thảm và nhấc hai gối gập 90° trên không trung.",
            ],
            "Xoay chậm 1.5s/nhịp · Duỗi thẳng chân còn lại ngang tầm ~30–45° vẫn giữ thắt lưng sát thảm.",
            "0.3 giây · Dừng nhẹ siết cứng cơ chéo bụng khi phần VAI hướng về phía gối đối diện.",
            "Thở ra dứt khoát · Xoay vai phải hướng tới đầu gối trái (không cần khuỷu phải chạm gối).",
            "Nghĩ 'XOAY NÁCH HƯỚNG VỀ GỐI' chứ không phải 'kéo cùi chỏ chạm gối' — tốc độ chậm hiệu quả gấp đôi!",
            [{
                "error": "Đan tay kéo gập cổ sát ngực và khép hai khuỷu tay vào mặt để chạm gối.",
                "risk": "Gây căng chấn thương cột sống cổ (Cervical Strain) và tập sai nhóm cơ.",
                "fix": "Giữ khoảng cách bằng một nắm tay giữa cằm và ngực, mở rộng khuỷu và xoay từ vai.",
            }],
        ),
        e(
            "DRAGON_FLAG",
            "Nâng toàn thân hạ chậm Dragon Flag",
            "Dragon Flag",
            "BODYWEIGHT",
            ["Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Back_Lats", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Quads"],
            [
                "Gập gãy thành hình chữ V ở khớp hông (Hip Flexion Piking)",
                "Võng sụp thắt lưng chạm đệm ghế khi hạ thân người xuống thấp",
            ],
            {"bench_position": "Nằm ngửa phần vai trên trên ghế, tay bám mép ghế sau đầu", "torso_angle_deg": "Giữ thân thẳng tăm tắp từ vai xuống mũi chân", "range_of_motion": "Hạ thân thẳng tới sát mặt ghế mà không chạm mông"},
            [
                "Nằm ngửa trên ghế phẳng sao cho hai tay vòng qua đầu nắm chặt hai mép ghế sau gáy, điểm tựa chỉ nằm ở vùng vai trên.",
                "Nâng dựng cả thân người thẳng đứng hướng lên trần như cây nến bằng cách gồng cứng toàn thân.",
            ],
            "3–4 giây · Hít sâu, giữ thân người THẲNG ĐƠ TỪ VAI ĐẾN GÓT CHÂN và hạ chậm xuống gần chạm mặt ghế.",
            "0.3 giây · Giữ thân lơ lửng cách mặt ghế vài cm — hông không chạm đệm, thắt lưng không võng.",
            "1.5 giây · Thở ra mạnh, gồng toàn bộ bụng – xô – mông kéo thẳng toàn thân dựng đứng trở lại.",
            "Tuyệt đối không được gập gãy ngang hông! Lưng và chân phải di chuyển như một thanh thép thẳng.",
            [{
                "error": "Gập gập khớp hông hình chữ V (Piking) hoặc để thắt lưng võng chạm đệm khi hạ.",
                "risk": "Tạo áp lực cực lớn lên cột sống cổ/vai và thắt lưng dưới.",
                "fix": "Tập phiên bản một chân co (Single-Leg Dragon Flag) trước khi giữ hai chân duỗi thẳng hoàn toàn.",
            }],
        ),
        e(
            "BAND_PULL_APART",
            "Kéo giãn dây kháng lực ngang ngực",
            "Resistance Band Pull-Apart",
            "BAND",
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Traps"],
            ["Mat_Muscle_Back_Lats"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Nhún cầu vai lên sát tai khi kéo căng dây kháng lực",
                "Ưỡn võng thắt lưng ra sau để ép hai tay chạm ngực",
            ],
            {"grip": "Nắm dây rộng bằng vai trước ngực (lòng bàn tay úp)", "arm_angle": "Cánh tay thẳng nhẹ ngang vai", "torso_angle_deg": "Đứng thẳng giữ bụng gồng"},
            [
                "Đứng thẳng hai chân rộng bằng vai, nắm đoạn dây kháng lực (độ rộng bằng vai) giơ thẳng hai tay ra trước ngang ngực.",
                "Hạ hai vai xuống xa tai và siết chặt cơ bụng chống ưỡn ngực võng lưng.",
            ],
            "2 giây · Hít vào, thu hai tay chậm rãi trở về trước ngực vẫn giữ độ căng nhẹ của dây.",
            "1 giây · Ép chặt hai bả vai vào nhau ở đỉnh động tác khi dây chạm nhẹ ngang xương ức.",
            "1 giây · Thở ra, kéo tách hai bàn tay thẳng sang ngang cho tới khi dây chạm ngực trên.",
            "Giữ cổ dài và vai thấp — kéo bằng hai xương bả vai ép vào nhau chứ không bẻ cong thắt lưng!",
            [{
                "error": "Nhún cầu vai cao sát tai và ưỡn ngửa lưng dưới (-10°) khi dây càng lúc càng căng.",
                "risk": "Làm cơ cầu vai trên quá căng cứng (Upper Trap Dominance) thay vì kích hoạt vai sau & lưng giữa.",
                "fix": "Chọn độ dày dây vừa phải để dễ dàng hạ thấp vai và ép sạch hai bả vai phía sau.",
            }],
        ),
        e(
            "BAND_PALLOF_PRESS",
            "Đẩy dây kháng lực chống xoay thân",
            "Band Pallof Press",
            "BAND",
            ["Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Back_Lats"],
            [
                "Để lực kéo của dây làm xoay vặn thân người hoặc hông về phía trụ neo",
                "Nhún cao vai lên tai khi duỗi tay ra trước",
            ],
            {"pulley_height": "Buộc dây ngang độ cao xương ức", "stance": "Đứng ngang trụ neo, chùng nhẹ gối (Athletic Stance)", "range_of_motion": "Đẩy thẳng tay ra trước dọc trục giữa thân"},
            [
                "Buộc dây kháng lực ngang tầm ngực, đứng xoay ngang vuông góc với trụ neo và bước xa ra vừa đủ tạo sức căng.",
                "Chùng nhẹ gối hạ trọng tâm thấp, hai tay đan ôm tay cầm đặt ngay giữa xương ức.",
            ],
            "2 giây · Hít vào, thu tay từ từ về lại giữa ngực vẫn giữ vai và hông thẳng tăm tắp hướng trước.",
            "1.5 giây · Giữ thẳng hai cánh tay vươn ra trước ngực chống lại hoàn toàn lực kéo ngang của dây.",
            "1 giây · Thở ra dứt khoát, đẩy thẳng hai tay ra xa ngay trước đường giữa ngực.",
            "Đây là bài CHỐNG XOAY (Anti-Rotation) — thắng bại nằm ở việc dây càng muốn kéo xoay người bạn bao nhiêu, bạn càng đứng im bấy nhiêu!",
            [{
                "error": "Xoay vặn cột sống và hông nghiêng về phía điểm buộc dây.",
                "risk": "Mất tác dụng khóa ổn định lõi sâu (Obliques & TVA) và gây xoắn lệch cột sống.",
                "fix": "Bước gần trụ neo lại 1 bước cho giảm lực kéo nếu chưa thể giữ vai hông thẳng tuyệt đối.",
            }],
        ),
        e(
            "BURPEE",
            "Chống đẩy bật nhảy toàn thân",
            "Burpee",
            "CARDIO",
            ["Mat_Muscle_Quads", "Mat_Muscle_Chest", "Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Triceps", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Calves"],
            [
                "Sụp võng thắt lưng xuống sàn khi đá hai chân ra sau vào tư thế Plank",
                "Tiếp đất cứng khớp gối và chụm hai đầu gối vào trong khi nhảy bật",
            ],
            {"stance": "Rộng bằng vai", "hand_width": "Chống chắc toàn bộ lòng bàn tay xuống sàn", "range_of_motion": "Plank chắc chắn -> thu chân -> bật nhảy mềm gối"},
            [
                "Đứng hai chân rộng bằng vai, chuẩn bị nhịp thở đều cho tổ hợp vận động đa khớp liên hoàn.",
                "Ngồi xổm đặt chắc hai bàn tay xuống sàn rộng bằng vai rồi bật gọn hai chân ra sau vào tư thế Plank thẳng.",
            ],
            "1 giây · Tiếp đất bằng ụ mũi bàn chân rồi lăn êm về cả bàn chân, chùng nhẹ hông gối hấp thụ lực.",
            "0.2 giây · Giữ phẳng lưng một nhịp ở tư thế Plank / hít đất chuẩn (không sụp võng thắt lưng).",
            "1.5 giây · Thu gọn hai chân về sát ngoài bàn tay rồi bật nhảy thẳng lên cao vỗ nhẹ hai tay trên đầu.",
            "Ưu tiên kỹ thuật Plank sạch ở đáy thay vì lao ầm ầm làm sụp lưng dưới khi thấm mệt!",
            [{
                "error": "Sụp võng thắt lưng ở pha Plank dưới đáy và tiếp đất chụm gối cứng khớp.",
                "risk": "Đau thắt lưng cấp tính và chấn thương khớp gối – gân Achilles do lặp lại cường độ cao.",
                "fix": "Có thể thay bật hai chân bằng bước từng chân ra sau (Step-back Burpee) khi nhịp tim quá cao.",
            }],
        ),
        e(
            "MOUNTAIN_CLIMBER",
            "Chống tay kéo gối leo núi tại chỗ",
            "Mountain Climber",
            "CARDIO",
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Quads"],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Calves"],
            ["Mat_Muscle_Chest", "Mat_Muscle_Glutes"],
            [
                "Nhỏng cao mông lên trần hoặc sụp võng thắt lưng xuống thảm",
                "Trượt lùi vai ra sau đường cổ tay khiến hông nhảy tưng lên xuống",
            ],
            {"hand_width": "Hai tay đặt thẳng dưới hai khớp vai", "torso_angle_deg": "Thân thẳng dốc như High Plank", "range_of_motion": "Kéo luân phiên gối hướng về ngực sát sàn"},
            [
                "Vào tư thế High Plank vững vàng: hai cổ tay nằm thẳng dưới vai, các ngón tay xòe bám sàn.",
                "Gồng cứng bụng và mông giữ mông thấp ngang vai thành một đường thẳng dốc ổn định.",
            ],
            "Liên tục · Đạp thẳng chân sau về vị trí Plank khi chân kia chuẩn bị co gối tiến lên.",
            "Tức thời · Giữ phần thân trên và mông gần như đứng yên bất động suốt nhịp chuyển chân.",
            "Nhanh kiểm soát · Thở ra dứt khoát theo nhịp, kéo luân phiên từng đầu gối tiến sát về phía ngực.",
            "Vai luôn nằm thẳng trên cổ tay và mông giữ thấp ngang vai — chỉ có đôi chân chạy bên dưới!",
            [{
                "error": "Nhỏng cao mông lên (+20 cm) và trượt lùi vai ra sau cổ tay khi chạy nhanh.",
                "risk": "Biến bài tập lõi tim mạch thành nhảy nhót lưng rời rạc và mỏi cổ tay.",
                "fix": "Chậm lại nhịp chuyển chân (Slow Mountain Climber) để cảm nhận cơ bụng khóa chặt khung chậu.",
            }],
        ),
        e(
            "JUMPING_JACK",
            "Bật nhảy dang tay chân",
            "Jumping Jack",
            "CARDIO",
            ["Mat_Muscle_Calves", "Mat_Muscle_Shoulders"],
            ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Tiếp đất bằng gót chân hoặc đầu gối khóa thẳng cứng gây sốc khớp",
                "Để hai đầu gối chụm vào trong (Knee Valgus) khi tiếp đất",
            ],
            {"foot_placement": "Tiếp đất êm trên ụ mũi bàn chân", "knee_bend": "Luôn giữ đầu gối chùng mềm ~15°", "arm_angle": "Vung tròn tay nhẹ nhàng qua đầu"},
            [
                "Đứng thẳng hai chân khép vừa, tay thả lỏng dọc hông và giữ đầu gối hơi chùng mềm sẵn sàng.",
                "Gồng nhẹ cơ lõi để ổn định cột sống trước khi bật nhảy.",
            ],
            "0.4 giây · Khép hai chân thu tay về thân, tiếp đất thật êm trên nửa trước bàn chân với gối hơi chùng.",
            "Tức thời · Mở rộng hai chân hơn vai, hai tay vỗ nhẹ trên đầu mà không rụt vai lên tai.",
            "0.4 giây · Bật nhảy tách nhẹ hai chân sang ngang đồng bộ với vung vòng cung hai tay lên cao.",
            "Tiếp đất êm không phát tiếng động lớn! Nếu tiếng chân giậm thình thịch là khớp gối đang chịu xóc.",
            [{
                "error": "Tiếp đất khóa cứng khớp gối và để hai gối đổ chụm vào trong.",
                "risk": "Gây đau xương ống đồng (Shin Splints) và quá tải khớp gối khi thực hiện số lần lớn.",
                "fix": "Luôn tiếp đất bằng mũi bàn chân và giữ đầu gối hơi chùng mềm như lò xo.",
            }],
        ),
        e(
            "HIGH_KNEES",
            "Chạy nâng cao đùi tại chỗ",
            "High Knees",
            "CARDIO",
            ["Mat_Muscle_Quads", "Mat_Muscle_Abs_Core", "Mat_Muscle_Calves"],
            ["Mat_Muscle_Glutes", "Mat_Muscle_Hamstrings"],
            ["Mat_Muscle_Shoulders"],
            [
                "Ngả lưng ra phía sau thay vì giữ thân thẳng hơi chúi nhẹ về trước",
                "Nâng gối thấp dưới hông và nện nặng cả gót chân xuống sàn",
            ],
            {"torso_angle_deg": "Thân thẳng hơi ngả tới 5°, bụng gồng", "arm_angle": "Đánh tay chéo nhịp 90° như chạy nước rút", "range_of_motion": "Nâng gối chạm độ cao ngang hông"},
            [
                "Đứng thẳng hông mở nhẹ, gập hai khuỷu tay 90° sát hai bên sườn sẵn sàng đánh tay đồng bộ.",
                "Nâng trọng tâm dồn lên ụ mũi bàn chân, sẵn sàng nhịp chạy tại chỗ.",
            ],
            "Liên tục · Hạ êm bằng mũi bàn chân (gót gần như không chạm nện nặng xuống sàn).",
            "Tức thời · Đưa đùi nâng lên ngang tầm hông song song mặt sàn ở mỗi bước.",
            "Nhanh dứt khoát · Đánh tay đối xứng nhịp nhàng với động tác kéo mạnh đầu gối hướng lên ngực.",
            "Thân trên giữ đứng thẳng (không ngửa ra sau) — đánh tay càng gọn nhanh thì chân nâng càng lẹ!",
            [{
                "error": "Ngả ngửa lưng ra sau (-16°) và nâng gối thấp nửa vời kèm nện nặng gót chân.",
                "risk": "Tạo xung chấn thẳng lên thắt lưng dưới và khớp cổ chân – ống đồng.",
                "fix": "Giữ thân hơi đổ nhẹ 5° về trước và đáp đất đàn hồi trên phần ụ mũi bàn chân.",
            }],
        ),
        e(
            "JUMP_SQUAT",
            "Squat bật nhảy bùng nổ",
            "Jump Squat",
            "CARDIO",
            ["Mat_Muscle_Quads", "Mat_Muscle_Glutes", "Mat_Muscle_Calves"],
            ["Mat_Muscle_Hamstrings"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Tiếp đất cứng khớp gối làm tiếng nện lớn (không hạ hông hấp thụ lực)",
                "Hai đầu gối chụm vào trong (Knee Valgus) khi chuẩn bị bật và lúc tiếp đất",
            ],
            {"stance": "Rộng bằng vai, mũi chân mở nhẹ 15°", "range_of_motion": "Hạ Quarter/Half Squat -> Bật tối đa -> Tiếp đất mềm", "arm_angle": "Đánh tay ra sau lấy đà rồi vung lên khi bật"},
            [
                "Đứng hai chân rộng bằng vai, mở gối tự nhiên theo mũi chân.",
                "Hạ hông ra sau vào tư thế Squat vừa (Quarter-to-Half Squat) đồng thời vung hai tay ra sau tích đà.",
            ],
            "1 giây · Chạm mũi bàn chân xuống trước rồi chuyển ngay thành gập hông – gối mềm mại hấp thụ xung lực.",
            "0.2 giây · Dừng ổn định tư thế Squat cân bằng ở đáy trước khi bắt đầu cú bật tiếp theo.",
            "0.5 giây · Thở mạnh dứt khoát, duỗi bùng nổ hông – gối – cổ chân vung tay bật thẳng lên không trung.",
            "Bật nhảy mạnh bao nhiêu thì lúc tiếp đất phải ÊM ÁI như con mèo đáp xuống thảm bấy nhiêu!",
            [{
                "error": "Tiếp đất với đầu gối thẳng cứng và hai gối đổ chụm vào trong (Knee Valgus).",
                "risk": "Nguy cơ chấn thương đứt dây chằng chéo trước (ACL) và đau sụn khớp gối cao nhất trong các bài nhảy.",
                "fix": "Luôn mở hai đầu gối sang ngoài khi hạ thấp hông tiếp đất và giữ âm thanh tiếp đất thật nhẹ.",
            }],
        ),
        e(
            "BOX_JUMP",
            "Nhảy bục tập sức bật Plyometric",
            "Box Jump",
            "CARDIO",
            ["Mat_Muscle_Quads", "Mat_Muscle_Glutes", "Mat_Muscle_Calves"],
            ["Mat_Muscle_Hamstrings"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Tiếp đất trên bục trong tư thế chụm gối (Knee Valgus) và gù lưng",
                "Nhảy bật ngược từ trên bục xuống thẳng mặt sàn gây quá tải gân gót",
            ],
            {"stance": "Đứng cách bục ~1 bàn chân, rộng bằng vai", "range_of_motion": "Tiếp đất mềm bằng cả bàn chân trên mặt bục -> Đứng thẳng hông", "foot_placement": "Bước xuống từng chân (Step down) để bảo vệ khớp"},
            [
                "Đứng cách mép bục gỗ/bục mút khoảng 25–35 cm, chọn chiều cao bục mà bạn có thể tiếp đất với đùi cao ngang hoặc trên song song.",
                "Hạ hông vừa phải tích lực với hai tay vung ra sau, mắt nhìn chắc lên mặt bục.",
            ],
            "1.5 giây · Đứng thẳng hết hông trên bục, sau đó BƯỚC TỪNG CHÂN XUỐNG thay vì nhảy ngược xuống.",
            "0.5 giây · Đứng hẳn hông thẳng trên mặt bục để hoàn tất trọn vẹn rep trước khi xuống.",
            "0.6 giây · Vung mạnh hai tay lên trên kết hợp duỗi bùng nổ hông nhảy gọn cả hai chân lên giữa mặt bục.",
            "Không đo thành tích bằng việc co gối thật cao ở trên bục thà rằng bục vừa tầm nhưng tiếp đất VỮNG & ÊM!",
            [{
                "error": "Hai gối chụm vào trong và lưng gù tròn đập mạnh bàn chân xuống mặt bục khi tiếp đất.",
                "risk": "Va đập gãy xương ống đồng vào cạnh bục nếu hụt chân hoặc rách dây chằng gối khi tiếp đất lệch.",
                "fix": "Chọn chiều cao bục hợp lý, mở hai gối theo mũi chân khi tiếp đất và luôn bước từng chân xuống.",
            }],
        ),
        e(
            "SKATER_JUMP",
            "Nhảy trượt băng ngang một chân",
            "Skater Jump",
            "CARDIO",
            ["Mat_Muscle_Glutes", "Mat_Muscle_Quads", "Mat_Muscle_Calves"],
            ["Mat_Muscle_Hamstrings", "Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Shoulders"],
            [
                "Đầu gối chân trụ đổ chụm vào trong (Knee Valgus) khi phanh dừng người",
                "Gù tròn gập sụp lưng khi với tay chéo xuống sàn",
            ],
            {"stance": "Nhảy ngang luân phiên L/R trên một chân trụ", "knee_bend": "Chùng hông đẩy ra sau hấp thụ lực ngang", "arm_angle": "Đánh tay tự nhiên như vận động viên trượt băng"},
            [
                "Hạ nhẹ trọng tâm trên một chân (gập nhẹ gối và đẩy hông ra sau), chân kia nhấc nhẹ khỏi sàn.",
                "Chuẩn bị đẩy ngang cơ thể sang bên đối diện như động tác trượt băng tốc độ.",
            ],
            "0.8 giây · Tiếp đất êm bằng mũi chân trụ, đẩy hông ra sau hãm đà ngang giữ gối thẳng hàng mũi chân.",
            "0.4 giây · Giữ thăng bằng ổn định một nhịp ngắn trên chân trụ (chân sau vắt nhẹ phía sau không cần chạm sàn).",
            "0.6 giây · Đạp mạnh cạnh trong bàn chân trụ bật ngang cơ thể sang bên còn lại.",
            "Hấp thụ lực tiếp đất bằng CƠ MÔNG đẩy ra sau chứ đừng để gối đổ xoay vào trong!",
            [{
                "error": "Đầu gối chân trụ sụp chụm vào trong (Valgus Collapse) kèm gù lưng khi hạ người.",
                "risk": "Chấn thương dây chằng chéo trước (ACL) và bong gân cổ chân do lực cắt ngang lớn.",
                "fix": "Thu hẹp cự ly nhảy ngang vừa đủ để có thể giữ thăng bằng êm ái trên một chân trong 0.5 giây.",
            }],
        ),
        e(
            "JUMP_ROPE",
            "Nhảy dây nhịp điệu đốt mỡ",
            "Jump Rope",
            "CARDIO",
            ["Mat_Muscle_Calves"],
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Quads"],
            ["Mat_Muscle_Abs_Core"],
            [
                "Bật nhảy quá cao trên không với đầu gối khóa cứng làm xóc khớp",
                "Quay cả cánh tay rộng ngang thân thay vì xoay gọn bằng cổ tay",
            ],
            {"elbow_position": "Khép nhẹ hai khuỷu tay gần sườn, quay cổ tay", "foot_placement": "Bật thấp chỉ vừa đủ dây lọt qua (~2–3 cm)", "knee_bend": "Giữ gối đàn hồi rất nhẹ"},
            [
                "Đứng thẳng giữ khuỷu tay khép gọn cạnh sườn (cẳng tay hơi hướng ra trước ~45°), cầm chắc hai tay cầm dây.",
                "Bắt đầu vung dây bằng chuyển động tròn gọn của hai CỔ TAY, mắt nhìn thẳng phía trước.",
            ],
            "0.2 giây · Tiếp đất nhẹ nhàng đàn hồi chỉ trên phần ụ mũi bàn chân (gót không nện xuống đất).",
            "Liên tục · Duy trì nhịp thở đều qua mũi/miệng và giữ cột sống thẳng tự nhiên.",
            "0.2 giây · Bật nhảy thấp đều nhịp vừa đủ cho sợi dây lướt qua dưới gan bàn chân (~2–4 cm).",
            "Nhảy càng THẤP và xoay cổ tay càng NHỎ thì bạn càng giữ sức bền lâu và bảo vệ bắp chân – khớp gối tốt nhất!",
            [{
                "error": "Nhảy quá cao với đầu gối cứng đơ và vung quay rộng cả hai cánh tay.",
                "risk": "Nhanh gây chuột rút bắp chân, đau viêm màng xương ống đồng (Shin Splints) và mỏi vai.",
                "fix": "Chậm nhịp lại, giữ khuỷu tay ép hờ cạnh hông và chỉ bật nhún đàn hồi trên mũi chân.",
            }],
        ),
        e(
            "BATTLE_ROPE_WAVE",
            "Vung sóng dây thừng chiến đấu",
            "Battle Rope Alternating Wave",
            "CARDIO",
            ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core"],
            ["Mat_Muscle_Traps", "Mat_Muscle_Quads", "Mat_Muscle_Back_Lats"],
            ["Mat_Muscle_Glutes"],
            [
                "Đứng thẳng gù tròn lưng dưới thay vì giữ thế tấn Quarter Squat phẳng lưng",
                "Nhún hai cầu vai lên sát tai khi vung dây nhanh",
            ],
            {"stance": "Rộng hơn vai, tấn Quarter Squat vững chắc", "torso_angle_deg": "Lưng phẳng nghiêng ~25–30°", "grip": "Cầm đầu dây bằng lòng bàn tay hướng vào nhau"},
            [
                "Đứng hạ trọng tâm vào tư thế Quarter Squat vững vàng, đẩy hông nhẹ ra sau giữ lưng phẳng và gồng cứng cơ lõi.",
                "Nắm chắc hai đầu dây thừng đặt hai tay trước hông với chút độ chùng tự nhiên ở sợi dây.",
            ],
            "Liên tục · Đánh luân phiên hai tay lên xuống biên độ ngang ngực – hông để tạo làn sóng đều về cột neo.",
            "Liên tục · Giữ thân dưới, lưng và hông đứng vững bất động như bức tượng trong suốt hiệp đánh dây.",
            "Nhanh bùng nổ · Dùng lực vai – cánh tay – lõi phát sóng liên tiếp đi hết chiều dài sợi dây.",
            "Hạ thấp trọng tâm và giữ lưng phẳng — làn sóng chạy trên dây chứ không chạy vào cột sống của bạn!",
            [{
                "error": "Gù tròn lưng dưới khi đứng cao gối và nhún cầu vai lên sát tai.",
                "risk": "Gây mỏi thắt lưng cấp tính và căng cơ cổ vai trên khi tập HIIT liên tục.",
                "fix": "Hạ nhẹ mông xuống 10 cm nữa, giữ ngực mở và đánh dây gọn vừa tầm hông tới ngực.",
            }],
        ),
        e(
            "BEAR_CRAWL",
            "Bò thấp kiểu gấu ổn định lõi",
            "Bear Crawl",
            "CARDIO",
            ["Mat_Muscle_Abs_Core", "Mat_Muscle_Shoulders", "Mat_Muscle_Quads"],
            ["Mat_Muscle_Chest", "Mat_Muscle_Triceps", "Mat_Muscle_Glutes"],
            ["Mat_Muscle_Calves"],
            [
                "Nhỏng cao mông lên trời mất tư thế mặt bàn song song sàn",
                "Lắc hông nghiêng mạnh sang hai bên mỗi khi nhấc tay – chân bước đi",
            ],
            {"hand_width": "Tay đặt dưới vai, gối gập 90° nhấc cách sàn 5 cm", "torso_angle_deg": "Lưng phẳng song song mặt sàn", "range_of_motion": "Bước chéo tay – chân đồng bộ (Tay P + Chân T)"},
            [
                "Vào tư thế Quadruped với tay thẳng dưới vai, gối thẳng dưới hông rồi nhấc cả hai đầu gối lên cách mặt sàn chỉ 3–5 cm.",
                "Giữ lưng phẳng như mặt bàn (sẵn sàng đặt một khối gỗ nhỏ trên thắt lưng không bị rơi).",
            ],
            "Liên tục · Đặt nhẹ bàn tay và mũi chân chạm sàn êm ái trước khi đổi nhịp chéo bên kia.",
            "Ổn định · Tuyệt đối không để mông nhô cao quá vai hay xoay lắc hông ngang theo bước.",
            "Bước chéo 0.6s · Phối hợp nhịp nhàng Tay Phải + Chân Trái tiến bước ngắn (~15–20 cm) cùng một lúc.",
            "Bước CỰC NGẮN và giữ đầu gối LƯỢN SÁT MẶT ĐẤT 5 cm — đó mới là Bear Crawl đúng chuẩn!",
            [{
                "error": "Đẩy mông vọt cao lên trời (Z cao) và lắc hông mạnh sang hai bên mỗi bước.",
                "risk": "Mất tác dụng rèn cơ lõi chống xoay và dễ gây quá tải dồn lên hai cổ tay.",
                "fix": "Chậm lại nhịp bước, co sát gối gần sàn 5 cm và kiểm soát bước nhỏ đều nhau.",
            }],
        ),
    ]
    return items


def build_100_catalog() -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    snap_path = _SCRIPT_DIR / "catalog_existing_39.json"
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    exercises: list[dict[str, Any]] = list(snap["exercises"])
    guides: dict[str, dict[str, Any]] = dict(snap["guides"])

    # Normalize existing 39 local bundled URL + BadForm text sync
    for ex in exercises:
        code = ex["code"]
        ex["model_3d_glb_url"] = f"assets/3d_bundled/clips/{code.lower()}.glb"
        ex["bundled"] = True
        ex["clips"] = ["Anim_GoodForm", "Anim_BadForm"]
        if code in _FIXED_39_WARNING_UPDATES:
            warns, details = _FIXED_39_WARNING_UPDATES[code]
            ex["bad_form_warnings"] = warns
            guides[code]["badFormDetails"] = details

    for ex_json, guide in _build_new_61_entries():
        code = ex_json["code"]
        exercises.append(ex_json)
        guides[code] = guide

    # Validate 100/100 integrity
    assert len(exercises) == 100, f"Expected 100 exercises, got {len(exercises)}"
    assert len(guides) == 100, f"Expected 100 guides, got {len(guides)}"
    seen_codes: set[str] = set()
    seen_ids: set[str] = set()
    for ex in exercises:
        code = ex["code"]
        assert code not in seen_codes, f"Duplicate code: {code}"
        assert ex["id"] not in seen_ids, f"Duplicate id: {ex['id']}"
        seen_codes.add(code)
        seen_ids.add(ex["id"])
        assert ex["equipment_type"] in VALID_EQUIPMENT_TYPES, f"Invalid equip {ex['equipment_type']} for {code}"
        assert ex["primary_muscles"], f"Empty primary_muscles for {code}"
        for m in ex["primary_muscles"] + ex.get("secondary_muscles", []) + ex.get("stabilizer_muscles", []):
            assert m in VALID_MUSCLE_MATERIALS, f"Invalid muscle '{m}' in {code}"
        assert ex.get("bad_form_warnings"), f"Empty bad_form_warnings in {code}"
        assert ex.get("setup_guide"), f"Empty setup_guide in {code}"
        g = guides[code]
        assert len(g["setupSteps"]) >= 2, f"setupSteps < 2 in {code}"
        assert g["eccentricDetail"] and g["isometricDetail"] and g["concentricDetail"] and g["mindMuscleCue"]
        assert g["badFormDetails"], f"Empty badFormDetails in {code}"

    return exercises, guides


def write_mock_m2_exercises_json(
    exercises: list[dict[str, Any]],
    checksum_by_code: dict[str, str],
    out_path: Path,
) -> None:
    enriched = []
    for ex in exercises:
        row = dict(ex)
        code = row["code"]
        if code in checksum_by_code:
            row["asset_checksum"] = checksum_by_code[code]
        row["model_3d_glb_url"] = f"assets/3d_bundled/clips/{code.lower()}.glb"
        row["bundled"] = True
        row["clips"] = ["Anim_GoodForm", "Anim_BadForm"]
        enriched.append(row)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"exercises": enriched}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _dart_str(s: str) -> str:
    escaped = (
        s.replace("\\", "\\\\")
        .replace("'", "\\'")
        .replace("$", "\\$")
        .replace("\r", "")
        .replace("\n", " ")
    )
    return f"'{escaped}'"


def write_exercise_coaching_guide_dart(
    exercises: list[dict[str, Any]],
    guides: dict[str, dict[str, Any]],
    out_path: Path,
) -> None:
    lines: list[str] = [
        "import '../../../core/database/workout_tables.drift.dart';",
        "",
        "/// Chi tiết một lỗi sai điển hình của bài tập.",
        "class ExerciseBadFormDetail {",
        "  const ExerciseBadFormDetail({",
        "    required this.error,",
        "    required this.risk,",
        "    required this.fix,",
        "  });",
        "",
        "  final String error;",
        "  final String risk;",
        "  final String fix;",
        "}",
        "",
        "/// Bộ hướng dẫn kỹ thuật 4 phần bằng Tiếng Việt tự nhiên cho từng bài tập 3D.",
        "class ExerciseCoachingGuide {",
        "  const ExerciseCoachingGuide({",
        "    required this.setupSteps,",
        "    required this.eccentricDetail,",
        "    required this.isometricDetail,",
        "    required this.concentricDetail,",
        "    required this.mindMuscleCue,",
        "    required this.badFormDetails,",
        "  });",
        "",
        "  final List<String> setupSteps;",
        "  final String eccentricDetail;",
        "  final String isometricDetail;",
        "  final String concentricDetail;",
        "  final String mindMuscleCue;",
        "  final List<ExerciseBadFormDetail> badFormDetails;",
        "",
        "  /// Lấy bộ hướng dẫn theo [ExerciseModel.code], fallback an toàn cho mọi bài tập mới.",
        "  static ExerciseCoachingGuide forExercise(ExerciseModel exercise) {",
        "    final curated = _guidesByCode[exercise.code.trim().toUpperCase()];",
        "    if (curated != null) {",
        "      return curated;",
        "    }",
        "    return _buildFallbackGuide(exercise);",
        "  }",
        "",
        "  /// Kiểm tra bài tập có bộ hướng dẫn biên soạn riêng hay không.",
        "  static bool hasCuratedGuide(String code) =>",
        "      _guidesByCode.containsKey(code.trim().toUpperCase());",
        "",
        "  static ExerciseCoachingGuide _buildFallbackGuide(ExerciseModel exercise) {",
        "    final setups = exercise.setupGuide.values",
        "        .map((v) => v.toString().trim())",
        "        .where((v) => v.isNotEmpty)",
        "        .toList();",
        "    final warnings = exercise.badFormWarnings",
        "        .map(",
        "          (w) => ExerciseBadFormDetail(",
        "            error: w,",
        "            risk: 'Làm giảm hiệu quả tác động vào nhóm cơ mục tiêu và tăng nguy cơ quá tải khớp.',",
        "            fix: 'Hạ bớt mức tạ, khóa chặt cơ lõi và thực hiện chậm đúng nhịp ở chế độ Chuẩn kỹ thuật.',",
        "          ),",
        "        )",
        "        .toList();",
        "    return ExerciseCoachingGuide(",
        "      setupSteps: setups.isNotEmpty",
        "          ? setups",
        "          : ['Ổn định tư thế bàn chân và khóa chắc xương bả vai trước khi phát lực.'],",
        "      eccentricDetail: '2–3 giây · Hít sâu vào bụng, hạ tạ có kiểm soát theo đúng quỹ đạo khớp.',",
        "      isometricDetail: '0.5–1 giây · Giữ chắc tư thế tại điểm chuyển hướng, tuyệt đối không bật nảy lấy đà.',",
        "      concentricDetail: '1–1.5 giây · Thở ra dứt khoát, phát lực đều đẩy/kéo bằng nhóm cơ mục tiêu.',",
        "      mindMuscleCue: 'Tập trung cảm nhận nhóm cơ chính co giãn qua từng milimét chuyển động.',",
        "      badFormDetails: warnings.isNotEmpty",
        "          ? warnings",
        "          : const [",
        "              ExerciseBadFormDetail(",
        "                error: 'Mất kiểm soát tốc độ và dùng đà thân người để hoàn thành nhịp tập.',",
        "                risk: 'Gây áp lực dư thừa lên cột sống thắt lưng và khớp.',",
        "                fix: 'Giữ nhịp hạ 2–3 giây và chuyển sang tab Lỗi sai trên mô hình 3D để đối chiếu.',",
        "              ),",
        "            ],",
        "    );",
        "  }",
        "",
        "  static const Map<String, ExerciseCoachingGuide> _guidesByCode = {",
    ]

    for ex in exercises:
        code = ex["code"]
        g = guides[code]
        lines.append(f"    '{code}': ExerciseCoachingGuide(")
        lines.append("      setupSteps: [")
        for s in g["setupSteps"]:
            lines.append(f"        {_dart_str(s)},")
        lines.append("      ],")
        lines.append(f"      eccentricDetail: {_dart_str(g['eccentricDetail'])},")
        lines.append(f"      isometricDetail: {_dart_str(g['isometricDetail'])},")
        lines.append(f"      concentricDetail: {_dart_str(g['concentricDetail'])},")
        lines.append(f"      mindMuscleCue: {_dart_str(g['mindMuscleCue'])},")
        lines.append("      badFormDetails: [")
        for b in g["badFormDetails"]:
            lines.append("        ExerciseBadFormDetail(")
            lines.append(f"          error: {_dart_str(b['error'])},")
            lines.append(f"          risk: {_dart_str(b['risk'])},")
            lines.append(f"          fix: {_dart_str(b['fix'])},")
            lines.append("        ),")
        lines.append("      ],")
        lines.append("    ),")

    lines.append("  };")
    lines.append("}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    exs, gmap = build_100_catalog()
    by_equip: dict[str, int] = {}
    for ex in exs:
        eq = ex["equipment_type"]
        by_equip[eq] = by_equip.get(eq, 0) + 1
    print(f"Validated {len(exs)} exercises & {len(gmap)} guides successfully.")
    print("Equipment breakdown:", json.dumps(by_equip, ensure_ascii=False))
