"""C36 (D-063): 공식 역할 원문 앱 파일 작성. Run python scripts/build_official_roles.py.

원문은 data/raw/의 eCFR XML·FDA PDF를 페이지 화면과 대조해 옮긴 것(method: text = 추출 텍스트와 같음,
image = 페이지 이미지에서 판독). 한국어는 참고 번역(공식 아님). 줄바꿈·줄넘김 하이픈만 정리, 단어는 원문 그대로
(원문의 오타·띄어쓰기 포함, 예: eCFR 'binolcular').
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.official_roles import CFR_KEY, COLUMNS, latest_clearances, pdf_url  # noqa: E402

APP = ROOT / "data" / "app"
ECFR_DATE = "2026-12-14"
CFR_URL = "https://www.ecfr.gov/current/title-21/chapter-I/subchapter-H/part-876/subpart-B/section-876.1500"

CFR_EN = ("An endoscope and accessories is a device used to provide access, illumination, and allow observation or "
          "manipulation of body cavities, hollow organs, and canals. The device consists of various rigid or flexible "
          "instruments that are inserted into body spaces and may include an optical system for conveying an image to "
          "the user's eye and their accessories may assist in gaining access or increase the versatility and augment "
          "the capabilities of the devices. Examples of devices that are within this generic type of device include "
          "cleaning accessories for endoscopes, photographic accessories for endoscopes, nonpowered anoscopes, "
          "binolcular attachments for endoscopes, pocket battery boxes, flexible or rigid choledochoscopes, "
          "colonoscopes, diagnostic cystoscopes, cystourethroscopes, enteroscopes, esophagogastroduodenoscopes, rigid "
          "esophagoscopes, fiberoptic illuminators for endoscopes, incandescent endoscope lamps, biliary "
          "pancreatoscopes, proctoscopes, resectoscopes, nephroscopes, sigmoidoscopes, ureteroscopes, urethroscopes, "
          "endomagnetic retrievers, cytology brushes for endoscopes, and lubricating jelly for transurethral surgical "
          "instruments. This section does not apply to endoscopes that have specialized uses in other medical "
          "specialty areas and that are covered by classification regulations in other parts of the device "
          "classification regulations.")
CFR_KO = ("내시경 및 부속품은 체강, 속이 빈 장기, 관(管)에 접근하고 빛을 비추며 이를 관찰하거나 조작할 수 있게 하는 데 "
          "쓰이는 기기이다. 이 기기는 신체 공간에 삽입되는 여러 경성 또는 연성 기구로 이루어지며, 사용자의 눈에 상을 전달하는 "
          "광학계를 포함할 수 있고, 그 부속품은 접근을 돕거나 기기의 활용 범위를 넓히고 기능을 보강할 수 있다. 이 일반 유형에 "
          "속하는 기기의 예: 내시경 세척 부속품, 내시경 사진 부속품, 비전동 항문경, 내시경용 쌍안 부착물, 휴대용 배터리 상자, "
          "연성 또는 경성 담도경, 대장내시경, 진단용 방광경, 방광요도경, 소장내시경, 식도위십이지장내시경, 경성 식도경, 내시경용 "
          "광섬유 조명기, 백열 내시경 램프, 담췌관경, 직장경, 절제경, 신장경, S상결장경, 요관경, 요도경, 내시경용 자석 회수기, "
          "내시경용 세포검사 브러시, 경요도 수술 기구용 윤활 젤리. 이 조항은 다른 진료 분야에서 특수 용도로 쓰이며 기기 분류 "
          "규정의 다른 부분에 해당 분류 규정이 있는 내시경에는 적용되지 않는다.")

IS4000_EN = ("The Intuitive Surgical Endoscopic Instrument Control System (da Vinci Surgical System, Models: IS4000 and "
             "IS4200) is intended to assist in the accurate control of Intuitive Surgical Endoscopic Instruments "
             "including rigid endoscopes, blunt and sharp endoscopic dissectors, scissors, scalpels, forceps/pick-ups, "
             "needle holders, endoscopic retractors, electrocautery and accessories for endoscopic manipulation of "
             "tissue, including grasping, cutting, blunt and sharp dissection, approximation, ligation, electrocautery, "
             "suturing, and delivery and placement of microwave and cryogenic ablation probes and accessories, during "
             "urologic surgical procedures, general laparoscopic surgical procedures, gynecologic laparoscopic surgical "
             "procedures, general thoracoscopic surgical procedures and thoracoscopically-assisted cardiotomy "
             "procedures. The system can also be employed with adjunctive mediastinotomy to perform coronary "
             "anastomosis during cardiac revascularization. The system is indicated for adult and pediatric use. It is "
             "intended to be used by trained physicians in an operating room environment in accordance with the "
             "representative, specific procedures set forth in the Professional Instructions for Use.")
IS4000_KO = ("Intuitive Surgical 내시경 기구 제어 시스템(da Vinci Surgical System, 모델 IS4000 및 IS4200)은 비뇨기과 수술, "
             "일반 복강경 수술, 부인과 복강경 수술, 일반 흉강경 수술 및 흉강경 보조 심장절개 수술 중에, 경성 내시경, 무딘·날카로운 "
             "내시경 박리기, 가위, 메스, 겸자/집게, 지침기, 내시경 견인기, 전기소작기, 그리고 조직의 내시경적 조작(잡기, 절단, "
             "무딘·날카로운 박리, 접합, 결찰, 전기소작, 봉합, 마이크로파·냉동 절제 프로브와 부속품의 전달·배치)을 위한 부속품을 "
             "포함한 Intuitive Surgical 내시경 기구의 정확한 제어를 보조하도록 의도되었다. 이 시스템은 심장 혈관재건술 중 관상동맥 "
             "문합을 위해 보조적 종격동절개술과 함께 쓰일 수도 있다. 이 시스템은 성인과 소아 사용을 적응증으로 한다. 훈련받은 의사가 "
             "수술실 환경에서 전문가용 사용설명서에 제시된 대표적·구체적 절차에 따라 사용하도록 의도되었다.")

SI_EN = ("The Intuitive Surgical Endoscopic Instrument Control System is intended to assist in the accurate control of "
         "Intuitive Surgical Endoscopic Instruments including rigid endoscopes, blunt and sharp endoscopic dissectors, "
         "scissors, scalpels, ultrasonic shears, forceps/pick-ups, needle holders, endoscopic retractors, stabilizers, "
         "electrocautery and accessories for endoscopic manipulation of tissue, including grasping, cutting, blunt and "
         "sharp dissection, approximation, ligation, electrocautery, suturing, and delivery and placement of microwave "
         "and cryogenic ablation probes and accessories, during urologic surgical procedures, general laparoscopic "
         "surgical procedures, gynecologic laparoscopic surgical procedures, transoral otolaryngology surgical "
         "procedures restricted to benign and malignant tumors classified as T1 and T2, general thoracoscopic surgical "
         "procedures, and thoracoscopically assisted cardiotomy procedures. The system can also be employed with "
         "adjunctive mediastinotomy to perform coronary anastomosis during cardiac revascularization. The system is "
         "indicated for adult and pediatric use (except for transoral otolaryngology surgical procedures). It is "
         "intended to be used by trained physicians in an operating room environment in accordance with the "
         "representative, specific procedures set forth in the Professional Instructions for Use.")
SI_KO = ("Intuitive Surgical 내시경 기구 제어 시스템은 비뇨기과 수술, 일반 복강경 수술, 부인과 복강경 수술, T1·T2로 분류된 "
         "양성·악성 종양에 한정한 경구강 이비인후과 수술, 일반 흉강경 수술 및 흉강경 보조 심장절개 수술 중에, 경성 내시경, "
         "무딘·날카로운 내시경 박리기, 가위, 메스, 초음파 가위, 겸자/집게, 지침기, 내시경 견인기, 조직 고정기(stabilizer), 전기소작기, 그리고 "
         "조직의 내시경적 조작(잡기, 절단, 무딘·날카로운 박리, 접합, 결찰, 전기소작, 봉합, 마이크로파·냉동 절제 프로브와 부속품의 "
         "전달·배치)을 위한 부속품을 포함한 Intuitive Surgical 내시경 기구의 정확한 제어를 보조하도록 의도되었다. 이 시스템은 "
         "심장 혈관재건술 중 관상동맥 문합을 위해 보조적 종격동절개술과 함께 쓰일 수도 있다. 이 시스템은 성인과 소아 사용을 적응증으로 한다"
         "(경구강 이비인후과 수술은 제외). 훈련받은 의사가 수술실 환경에서 전문가용 사용설명서에 제시된 대표적·구체적 "
         "절차에 따라 사용하도록 의도되었다.")

SP_EN = ("da Vinci SP Surgical System, Model SP1098:\n"
         "The Intuitive Surgical Endoscopic Instrument Control System (da Vinci SP Surgical System, Model SP1098) is "
         "intended to assist in the accurate control of Intuitive Surgical da Vinci SP Instruments during urologic, "
         "colorectal, and general thoracoscopic surgical procedures that are appropriate for a single port approach; "
         "and transoral otolaryngology surgical procedures in the oropharynx restricted to benign tumors and malignant "
         "tumors classified as T1 and T2. The system is also indicated for use in nipple sparing mastectomy (NSM) "
         "procedures. The system is indicated for adult use. It is intended for use by trained physicians in an "
         "operating room environment in accordance with the representative, specific procedures set forth in the "
         "Professional Instructions for Use.\n\n"
         "da Vinci SP Instruments:\n"
         "Intuitive Surgical da Vinci SP Instruments are controlled by the da Vinci SP Surgical System, Model SP1098, "
         "and include flexible endoscopes, blunt and sharp endoscopic dissectors, scissors, forceps/pick-ups, needle "
         "holders, endoscopic retractors, electrocautery and accessories for endoscopic manipulation of tissue, "
         "including grasping, cutting, blunt and sharp dissection, approximation, ligation, electrocautery, and "
         "suturing through a single port. The system is indicated for urologic, colorectal, and general thoracoscopic "
         "surgical procedures that are appropriate for a single port approach; and transoral otolaryngology surgical "
         "procedures in the oropharynx restricted to benign tumors and malignant tumors classified as T1 and T2. The "
         "system is also indicated for use in nipple sparing mastectomy (NSM) procedures. The system is indicated for "
         "adult use. It is intended for use by trained physicians in an operating room environment in accordance with "
         "the representative, specific procedures set forth in the Professional Instructions for Use.")
SP_KO = ("da Vinci SP Surgical System, 모델 SP1098: Intuitive Surgical 내시경 기구 제어 시스템(da Vinci SP Surgical System, "
         "모델 SP1098)은 단일 포트 접근이 적합한 비뇨기과·대장항문·일반 흉강경 수술과, 양성 종양 및 T1·T2로 분류된 악성 종양에 한정한"
         " 구인두 경구강 이비인후과 수술 중에 Intuitive Surgical da Vinci SP 기구의 정확한 제어를 보조하도록 의도되었다. "
         "이 시스템은 유두보존 유방절제술(NSM)에도 적응증이 있다. 이 시스템은 성인 사용을 적응증으로 한다. 훈련받은 의사가 "
         "수술실 환경에서 전문가용 사용설명서에 제시된 대표적·구체적 절차에 따라 사용하도록 의도되었다. "
         "da Vinci SP 기구: Intuitive Surgical da Vinci SP 기구는 da Vinci SP Surgical System(모델 SP1098)으로 제어되며, 연성 "
         "내시경, 무딘·날카로운 내시경 박리기, 가위, 겸자/집게, 지침기, 내시경 견인기, 전기소작기, 그리고 단일 포트를 통한 조직의 "
         "내시경적 조작(잡기, 절단, 무딘·날카로운 박리, 접합, 결찰, 전기소작, 봉합)을 위한 부속품을 포함한다. 이 시스템은 단일 포트 "
         "접근이 적합한 비뇨기과·대장항문·일반 흉강경 수술과, 양성 종양 및 T1·T2로 분류된 악성 종양에 한정한 구인두 경구강 "
         "이비인후과 수술을 적응증으로 한다. 이 시스템은 유두보존 유방절제술(NSM)에도 적응증이 있다. 이 시스템은 성인 사용을 적응증으로 한다"
         ". 훈련받은 의사가 수술실 환경에서 전문가용 사용설명서에 제시된 대표적·구체적 절차에 따라 사용하도록 의도되었다.")

X_EN = ("The Intuitive Surgical Endoscopic Instrument Control System (da Vinci X Surgical System, Model IS4200) is "
        "intended to assist in the accurate control of Intuitive Surgical Endoscopic Instruments including rigid "
        "endoscopes, blunt and sharp endoscopic dissectors, scissors, scalpels, forceps/pick-ups, needle holders, "
        "endoscopic retractors, electrocautery and accessories for endoscopic manipulation of tissue, including "
        "grasping, cutting, blunt and sharp dissection, approximation, ligation, electrocautery, suturing, and delivery "
        "and placement of microwave and cryogenic ablation probes and accessories, during urologic surgical "
        "procedures, general laparoscopic surgical procedures, gynecologic laparoscopic surgical procedures, general "
        "thoracoscopic surgical procedures and thoracoscopically assisted cardiotomy procedures. The system can also "
        "be employed with adjunctive mediastinotomy to perform coronary anastomosis during cardiac revascularization. "
        "The system is indicated for adult and pediatric use. It is intended to be used by trained physicians in an "
        "operating room environment in accordance with the representative, specific procedures set forth in the "
        "Professional Instructions for Use.")
X_KO = IS4000_KO.replace("(da Vinci Surgical System, 모델 IS4000 및 IS4200)", "(da Vinci X Surgical System, 모델 IS4200)")

S_EN = ("Connect\u2122 for da Vinci\u00ae Surgical System(s) is an accessory intended for use by trained surgical "
        "proctors to (1) communicate and provide surgical advice to the operating surgeon when using da Vinci Surgical "
        "System(s) and (2) view surgical procedures related to the use of da Vinci Surgical System(s) using the Remote "
        "Proctor Interface. The wireless connectivity option provides a suitable alternative for the wired Ethernet "
        "connection between the da Vinci Surgical System(s) and the hospital's Internet Protocol (IP) infrastructure.")
S_KO = ("Connect\u2122 for da Vinci\u00ae Surgical System(s)는 훈련받은 수술 지도의(proctor)가 (1) da Vinci Surgical System을 사용하는 집도의와 소통하고 수술 조언을 제공하며, (2) 원격 지도 인터페이스(Remote Proctor Interface)를 이용해 da Vinci Surgical System"
        " 사용과 관련된 수술 과정을 보도록 의도된 부속품이다. 무선 연결 옵션은 da Vinci Surgical System과 병원 "
        "인터넷 프로토콜(IP) 기반 시설 사이의 유선 이더넷 연결을 대신할 수 있는 적합한 대안을 제공한다.")

IS5000_SYS_EN = ("The Intuitive Surgical Endoscopic Instrument Control System (da Vinci Surgical System, Model IS5000) "
                 "shall assist in the accurate control of Intuitive Surgical Endoscopic Instruments including rigid "
                 "endoscopes, blunt and sharp endoscopic dissectors, scissors, scalpels, forceps/pick-ups, needle "
                 "holders, endoscopic retractors, electrocautery and accessories for endoscopic manipulation of tissue, "
                 "including grasping, cutting, blunt and sharp dissection, approximation, ligation, electrocautery, "
                 "suturing, and delivery and placement of microwave and cryogenic ablation probes and accessories, "
                 "during urologic surgical procedures, general laparoscopic surgical procedures, gynecologic "
                 "laparoscopic surgical procedures, and general thoracoscopic surgical procedures. The system is also "
                 "indicated for selected thoracoscopically-assisted cardiac surgical procedures using the non-force "
                 "feedback instruments. The system is indicated for adult use.\n\n"
                 "It is intended to be used by trained physicians in an operating room environment in accordance with "
                 "the representative specific procedures set forth in the Professional Instructions for Use.\n\n"
                 "Contraindication: Use of the force feedback needle driver is contraindicated in hysterectomy and "
                 "myomectomy due to the risk of vaginal bleeding requiring hospital readmission and/or the need for "
                 "additional procedures. The use of non-force feedback needle drivers is recommended for suturing in "
                 "these procedures.")
IS5000_SYS_KO = ("Intuitive Surgical 내시경 기구 제어 시스템(da Vinci Surgical System, 모델 IS5000)은 비뇨기과 수술, 일반 "
                 "복강경 수술, 부인과 복강경 수술 및 일반 흉강경 수술 중에, 경성 내시경, 무딘·날카로운 내시경 박리기, 가위, 메스, "
                 "겸자/집게, 지침기, 내시경 견인기, 전기소작기, 그리고 조직의 내시경적 조작(잡기, 절단, 무딘·날카로운 박리, 접합, "
                 "결찰, 전기소작, 봉합, 마이크로파·냉동 절제 프로브와 부속품의 전달·배치)을 위한 부속품을 포함한 Intuitive Surgical "
                 "내시경 기구의 정확한 제어를 보조한다. 이 시스템은 힘 피드백이 없는 기구를 사용하는 선별된 흉강경 보조 심장 수술에도 적응증이 있다"
                 ". 이 시스템은 성인 사용을 적응증으로 한다. 훈련받은 의사가 수술실 환경에서 전문가용 사용설명서에 제시된 "
                 "대표적 구체적 절차에 따라 사용하도록 의도되었다. 금기: 힘 피드백 지침기는 재입원이 필요한 질 출혈 및/또는 추가 시술이 "
                 "필요해질 위험 때문에 자궁절제술과 근종절제술에 사용이 금기이다. 이 수술들의 봉합에는 힘 피드백이 없는 지침기 사용이 "
                 "권고된다.")

FF_EN = ("The da Vinci Force Feedback Instruments are 8 mm, multi-use endoscopic instruments intended to be used with "
         "the da Vinci Surgical System, Model IS5000. These instruments have an articulating wrist that gives surgeons "
         "natural dexterity and range of motion, and possess the ability to render forces measured at the instrument "
         "tip to the hand controls at the Surgeon Console of the IS5000 System. Each instrument performs one or more "
         "surgical tasks such as suturing,grasping, and tissue manipulation.\n\n"
         "Indications for use of the da Vinci Force Feedback Instruments are covered as part of the da Vinci Surgical "
         "System, Model IS5000. The most recent cleared indications for use, which are not anticipated to be modified "
         "in the upcoming 510(k), are listed for reference below.\n\n"
         "Da Vinci Surgical System, Model IS5000:\n"
         "The Intuitive Surgical Endoscopic Instrument Control System (da Vinci Surgical System, Model IS5000) shall "
         "assist in the accurate control of Intuitive Surgical Endoscopic Instruments including rigid endoscopes, blunt "
         "and sharp endoscopic dissectors, scissors, scalpels, forceps/pick-ups, needle holders, endoscopic retractors, "
         "electrocautery and accessories for endoscopic manipulation of tissue, including grasping, cutting, blunt and "
         "sharp dissection, approximation,ligation, electrocautery, suturing, and delivery and placement of microwave "
         "and cryogenic ablation probes and accessories, during urologic surgical procedures, general laparoscopic "
         "surgical procedures, gynecologic laparoscopic surgical procedures and general thoracoscopic surgical "
         "procedures. The system is indicated for adult use.\n"
         "It is intended to be used by trained physicians in an operating room environment in accordance with the "
         "representative, specific procedures set forth in the Professional Instructions for Use.\n\n"
         "Contraindication:\n"
         "Use of the force feedback needle driver is contraindicated in hysterectomy and myomectomy due to the risk of "
         "vaginal bleeding requiring hospital readmission and/or the need for additional procedures. The use of "
         "non-force feedback needle drivers is recommended for suturing in these procedures.")
FF_KO = ("da Vinci Force Feedback Instruments는 da Vinci Surgical System(모델 IS5000)과 함께 쓰도록 의도된 8 mm 다회용 "
         "내시경 기구이다. 이 기구들은 외과의에게 자연스러운 손재주와 운동 범위를 주는 관절형 손목이 있고, 기구 끝에서 측정한 힘을 "
         "IS5000 시스템 Surgeon Console의 손 조작부로 전달하는 기능을 갖는다. 각 기구는 봉합, 잡기, 조직 조작 같은 수술 작업을 하나 "
         "이상 수행한다. da Vinci Force Feedback Instruments의 적응증은 da Vinci Surgical System(모델 IS5000)의 일부로 다룬다. "
         "가장 최근 허가된 적응증(향후 510(k)에서 바뀔 것으로 예상되지 않음)을 아래에 참고로 적는다. "
         "Da Vinci Surgical System, 모델 IS5000: Intuitive Surgical 내시경 기구 제어 시스템(da Vinci Surgical System, 모델 IS5000)은 "
         "비뇨기과 수술, 일반 복강경 수술, 부인과 복강경 수술 및 일반 흉강경 수술 중에, 경성 내시경, 무딘·날카로운 내시경 박리기, "
         "가위, 메스, 겸자/집게, 지침기, 내시경 견인기, 전기소작기, 그리고 조직의 내시경적 조작(잡기, 절단, 무딘·날카로운 박리, 접합, "
         "결찰, 전기소작, 봉합, 마이크로파·냉동 절제 프로브와 부속품의 전달·배치)을 위한 부속품을 포함한 Intuitive Surgical 내시경 "
         "기구의 정확한 제어를 보조한다. 이 시스템은 성인 사용을 적응증으로 한다. 훈련받은 의사가 수술실 환경에서 전문가용 "
         "사용설명서에 제시된 대표적·구체적 절차에 따라 사용하도록 의도되었다. 금기: 힘 피드백 지침기는 재입원이 필요한 질 출혈 "
         "및/또는 추가 시술이 필요해질 위험 때문에 자궁절제술과 근종절제술에 사용이 금기이다. 이 수술들의 봉합에는 힘 피드백이 없는 "
         "지침기 사용이 권고된다.")

# 기종 → (K 번호, PDF 쪽, 방법, 원문, 번역). K 번호는 latest_clearances()와 일치해야 한다.
IFU = {
    "da Vinci Xi": ("K231224", 3, "text", IS4000_EN, IS4000_KO),
    "da Vinci Si": ("K123463", 6, "image", SI_EN, SI_KO),
    "da Vinci SP": ("K252675", 4, "text", SP_EN, SP_KO),
    "da Vinci X": ("K171294", 3, "image", X_EN, X_KO),
    "da Vinci S": ("K123840", 6, "image", S_EN, S_KO),
    "da Vinci(모델 미표기)": ("K261823", 4, "image", IS5000_SYS_EN, IS5000_SYS_KO),
    "EndoWrist·기구·부속": ("K253986", 4, "image", FF_EN, FF_KO),
}


def main():
    latest = latest_clearances(APP)
    assert set(latest) == set(IFU), (set(latest), set(IFU))
    rows = [{"key": CFR_KEY, "k_number": "", "decision_date": "", "source_url": CFR_URL, "page": "",
             "method": "text", "text_en": CFR_EN, "text_ko": CFR_KO}]
    for group, (k, page, method, en, ko) in IFU.items():
        assert latest[group].k_number == k, (group, latest[group].k_number, k)
        rows.append({"key": group, "k_number": k, "decision_date": latest[group].decision_date,
                     "source_url": pdf_url(k), "page": str(page), "method": method, "text_en": en, "text_ko": ko})
    with open(APP / "official_roles.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    meta = {"ecfr_date": ECFR_DATE, "collected": "2026-12-17", "rule": "D-063",
            "pdf_source": "https://www.accessdata.fda.gov/cdrh_docs/"}
    (APP / "official_roles_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n",
                                                   encoding="utf-8")
    print(len(rows), "rows")


if __name__ == "__main__":
    main()
