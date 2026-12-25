#!/usr/bin/env python3

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from analyze_record import (
    active_rule_context,
    analyze,
    analyze_batch,
    compare_before_after,
    find_similar_pairs,
    load_year_rules,
    positive_int,
    read_batch_file,
    read_batch_tsv,
    read_utf8_text,
)

SKILL_ROOT = Path(__file__).resolve().parents[1]


class AnalyzeRecordTests(unittest.TestCase):
    def test_evidence_rich_subject_entry(self) -> None:
        result = analyze(
            "통계 자료의 출처를 비교하고 표본의 한계를 분석하여 보고서를 작성함. "
            "피드백을 반영해 그래프의 축을 수정하고 결론을 보완함.",
            field="subject",
        )
        warnings = " ".join(result["warnings"])
        self.assertNotIn("행동을 보여 주는 동사", warnings)
        self.assertNotIn("산출물·자료·과정 근거가 약합니다", warnings)

    def test_information_subject_evidence_is_not_misclassified_as_lacking_subject_context(self) -> None:
        result = analyze(
            "입력 데이터를 정제하고 알고리즘을 구현하여 테스트 결과를 코드로 기록함. "
            "오류를 수정해 처리 절차를 보완함.",
            field="subject",
        )
        self.assertNotIn("교과세특인데 교과 개념·과제·탐구 방법이 충분히 드러나지 않습니다", result["warnings"])

    def test_science_measurement_context_is_not_misclassified(self) -> None:
        result = analyze(
            "잎 면적 측정에서 촬영 거리와 조명 조건을 통제해 재측정하고 오차 원인을 설명함.",
            field="subject",
        )
        self.assertNotIn("교과세특인데 교과 개념·과제·탐구 방법이 충분히 드러나지 않습니다", result["warnings"])

    def test_vague_judgment_is_flagged(self) -> None:
        result = analyze("매우 성실하고 적극적이며 리더십이 뛰어남.", field="behavior")
        warnings = " ".join(result["warnings"])
        self.assertIn("근거가 약합니다", warnings)
        self.assertIn("반복 관찰", warnings)

    def test_admission_language_and_target_length_are_flagged(self) -> None:
        result = analyze(
            "지원 대학 인재상에 부합하여 합격 가능성이 높음.",
            field="other",
            target_chars=10,
        )
        warnings = " ".join(result["warnings"])
        self.assertIn("목표 글자 수", warnings)
        self.assertIn("입시·대학 맞춤 표현", warnings)

    def test_personal_identifiers_are_flagged(self) -> None:
        result = analyze("연락처 010-1234-5678, 이메일 student@example.com", field="other")
        warnings = " ".join(result["warnings"])
        self.assertIn("전화번호", warnings)
        self.assertIn("이메일", warnings)

    def test_2026_prohibited_candidates_are_flagged(self) -> None:
        result = analyze(
            "교내 경진대회에서 수상하고 방과후학교 K-MOOC 강좌를 수강함.",
            field="subject",
        )
        warnings = " ".join(result["warnings"])
        self.assertIn("금지 또는 조건 확인", warnings)
        self.assertIn("대회·수상", warnings)
        self.assertIn("K-MOOC·MOOC·KOCW", warnings)
        self.assertIn("방과후학교", warnings)

    def test_2026_extended_prohibited_candidates_are_flagged(self) -> None:
        result = analyze(
            "서울대 진학이 기대됨. 한빛대에 입학함. 토익 900점. OO학원 강사의 지도를 받음. "
            "새롬고등학교 및 한빛고 재학 중임.",
            field="subject",
        )
        prohibited = result["signals"]["prohibited"]
        self.assertIn("서울대 등 대학 약칭·별칭 후보", prohibited)
        self.assertIn("공인어학시험", prohibited)
        self.assertIn("학원 강사 등 사교육·외부활동 후보", prohibited)
        self.assertIn("재학 학교 식별 후보", prohibited)

    def test_2026_extended_prohibited_patterns_avoid_common_false_positives(self) -> None:
        result = analyze("기대됨. 확대함. 최대값을 구함. AI 활용 방안을 설명함.", field="subject")
        prohibited = result["signals"]["prohibited"]
        self.assertNotIn("서울대 등 대학 약칭·별칭 후보", prohibited)
        self.assertNotIn("공인어학시험", prohibited)
        self.assertNotIn("학원 강사 등 사교육·외부활동 후보", prohibited)
        self.assertNotIn("재학 학교 식별 후보", prohibited)

    def test_school_identification_pattern_excludes_connective_endings(self) -> None:
        positive = analyze("한빛고 재학 중임. 새롬고등학교에 재학함. 과학고에서 수업함.")
        self.assertIn("재학 학교 식별 후보", positive["signals"]["prohibited"])

        for text in (
            "예상과 다른 결과의 원인을 토의하고 기대 효과를 정리함.",
            "선생님이 되고 싶다고 밝힘.",
            "친구가 옳다고 인정하고 수정함.",
            "교내 대회는 제외하고 수업 중 발표만 기록함.",
            "보고서를 작성함.",
            "비교하고 정리함.",
            "참고 자료를 제시함.",
        ):
            with self.subTest(text=text):
                result = analyze(text, field="subject")
                self.assertNotIn("재학 학교 식별 후보", result["signals"]["prohibited"])

    def test_common_subject_words_are_not_prohibited_candidates(self) -> None:
        # 사회·역사·국어 세특에 흔한 낱말이 대학 약칭·학교명·대회로 잡히지 않아야 한다.
        labels = ("서울대 등 대학 약칭·별칭 후보", "대회·수상", "재학 학교 식별 후보")
        middle_rules = load_year_rules("2026", level="middle")
        for text in (
            "현대 사회의 세대 갈등을 주제로 시대의 변화를 분석하고 그대로 정리하여 발표함.",
            "고대 그리스 민주정과 연대 의식을 비교하고 체육대회 응원 문화와 연결해 설명함. 수상 스포츠 안전 수칙을 조사함.",
            "공익광고를 분석하고 목표를 세워 표현함. 매우 우수함.",
            "근대 국가와 청년세대의 역할을 비교하고 이대로 두면 생길 문제를 무대에서 발표함.",
            "교통사고 예방 캠페인을 기획하고 체육 대회 운영을 도움. 그래프의 막대를 비교함.",
        ):
            for rules in (None, middle_rules):
                with self.subTest(text=text, middle=rules is not None):
                    prohibited = analyze(text, field="subject", rules=rules)["signals"]["prohibited"]
                    for label in labels:
                        self.assertNotIn(label, prohibited)

    def test_common_record_phrases_are_not_prohibited_candidates(self) -> None:
        # 2026-11-27 문체 예시 대조에서 걸린 일반 표현: '~대로', '~대' 꼴 보통 명사, 배구의 토스, 의사소통·의사결정, 원고.
        middle_rules = load_year_rules("2026", level="middle")
        cases = (
            ("실험 결과를 토대로 오차 원인을 분석하고 나름대로 정리한 뒤 계획대로 실행함.", "서울대 등 대학 약칭·별칭 후보"),
            ("뼈대를 세우고 지지대를 보완함. 1990년대 자료로 공감대를 형성하고 시간대와 연령대를 비교함.", "서울대 등 대학 약칭·별칭 후보"),
            ("배구 수업에서 언더핸드 토스 동작을 10회 연속 성공함.", "공인어학시험"),
            ("모둠원과 의사소통하며 보호자 설문 자료를 정리하여 의사결정 과정을 설명함.", "부모·친인척의 사회경제적 지위"),
            ("발표원고를 스스로 수정하여 근거 자료를 보완함.", "재학 학교 식별 후보"),
            ("전망대에서 별을 관측하고 환태평양 조산대와 평야지대의 분포를 조사함.", "서울대 등 대학 약칭·별칭 후보"),
            ("실험대를 정리하고 구조대의 역할과 아열대 고압대의 특징을 발표함.", "서울대 등 대학 약칭·별칭 후보"),
            ("해외 사례를 조사하는 활동에서 자료를 비교함.", "해외 활동"),
            ("수상한 점을 발견하여 질문함.", "대회·수상"),
            ("책을 읽고 출판 과정을 조사함.", "도서 출간"),
        )
        for text, label in cases:
            for rules in (None, middle_rules):
                with self.subTest(text=text, middle=rules is not None):
                    self.assertNotIn(label, analyze(text, field="subject", rules=rules)["signals"]["prohibited"])

    def test_real_prohibited_candidates_are_still_flagged(self) -> None:
        middle_rules = load_year_rules("2026", level="middle")
        cases = (
            ("한빛대로 진학함.", "서울대 등 대학 약칭·별칭 후보", True),
            ("한빛대 교수의 강연을 들음.", "서울대 등 대학 약칭·별칭 후보", True),
            ("토스 레벨 7을 취득함.", "공인어학시험", True),
            ("토스 170점을 받음.", "공인어학시험", True),
            ("부모의 직업이 의사임.", "부모·친인척의 사회경제적 지위", True),
            ("을지대에 진학함.", "서울대 등 대학 약칭·별칭 후보", True),
            ("부산대에서 열린 캠프에 참가함.", "서울대 등 대학 약칭·별칭 후보", True),
            ("해외 봉사활동에 참여함.", "해외 활동", True),
            ("해외에서 2주간 봉사함.", "해외 활동", True),
            ("최우수상을 수상한 바 있음.", "대회·수상", True),
            ("책을 출간함.", "도서 출간", True),
            ("서울대 진학을 희망함.", "서울대 등 대학 약칭·별칭 후보", True),
            ("연대에 합격함.", "서울대 등 대학 약칭·별칭 후보", True),
            ("고대 진학을 목표로 함.", "서울대 등 대학 약칭·별칭 후보", True),
            ("연세대에 진학함.", "서울대 등 대학 약칭·별칭 후보", True),
            ("명지대에서 열린 캠프에 참가함.", "서울대 등 대학 약칭·별칭 후보", True),
            ("서울교대에 합격함.", "서울대 등 대학 약칭·별칭 후보", True),
            ("교내 경시대회 수상.", "대회·수상", True),
            ("과학경진대회 입상.", "대회·수상", True),
            ("토론대회에서 최우수상을 수상함.", "대회·수상", True),
            ("한빛고 재학 중임.", "재학 학교 식별 후보", False),
            ("대광고 재학 중임.", "재학 학교 식별 후보", False),
        )
        for text, label, also_middle in cases:
            for rules in (None, middle_rules) if also_middle else (None,):
                with self.subTest(text=text, middle=rules is not None):
                    self.assertIn(label, analyze(text, field="subject", rules=rules)["signals"]["prohibited"])

    def test_term_in_both_action_and_evidence_lists_counts_once_against_judgments(self) -> None:
        # '발표'를 행동과 근거로 두 번 세면 판단 표현 2개와 같아져 비중 경고가 빠진다.
        warnings = "\n".join(analyze("성실하고 적극적임. 발표함.", field="other")["warnings"])
        self.assertIn("판단적 표현의 비중이 행동·근거 표현보다 높습니다.", warnings)

    def test_single_character_evidence_term_is_counted_as_a_word(self) -> None:
        # '표'가 발표·목표·표현의 일부로 세어지면 판단 표현만 있는 기록의 경고가 사라진다.
        result = analyze("공익광고를 분석하고 목표를 세워 표현함. 매우 우수함.", field="subject")
        self.assertNotIn("표", result["signals"]["evidence"])
        self.assertIn("판단적 표현은 있으나 이를 뒷받침할 산출물·자료·과정 근거가 약합니다.", result["warnings"])
        counted = analyze("조사 결과를 표로 정리하고 표에서 경향을 찾음. 도표를 그림.", field="subject")
        self.assertEqual(counted["signals"]["evidence"].get("표"), 2)
        self.assertEqual(counted["signals"]["evidence"].get("도표"), 1)

    def test_missing_growth_terms_do_not_ask_for_a_growth_story(self) -> None:
        warnings = " ".join(analyze("자료를 조사하여 보고서를 작성함.", field="subject")["warnings"])
        self.assertIn("확인되지 않은 성장 과정은 덧붙이지 마세요", warnings)
        self.assertNotIn("필요한 기록인지 확인하세요", warnings)

    def test_service_area_warning_uses_rule_school_year(self) -> None:
        rules = dict(load_year_rules("2026"), school_year="2027")
        warnings = " ".join(analyze("봉사 활동을 함.", field="creative", area="service", grade=1, rules=rules)["warnings"])
        self.assertIn("봉사활동 영역은 2027학년도 3학년에만 있음", warnings)

    def test_service_area_is_checked_as_one_record_not_as_remarks(self) -> None:
        # 기재요령에는 봉사활동 특기사항 칸이 없다(3학년 봉사 영역은 실적만 입력). 실적 한 건의 활동내용 50자로 센다.
        for level in ("high", "middle"):
            rules = load_year_rules("2026", level=level)
            self.assertNotIn("service", rules["field_limits_v2"]["creative"])
            within = analyze("가" * 50, field="creative", area="service", grade=3, rules=rules)
            over = analyze("가" * 51, field="creative", area="service", grade=3, rules=rules)
            with self.subTest(level=level):
                self.assertEqual(150, within["metrics"]["default_neis_byte_limit"])
                self.assertIn("봉사활동 실적 활동내용(실적별) 50자/150Byte", within["metrics"]["resolved_limit_label"])
                self.assertNotIn("참고 바이트 한도", " ".join(within["warnings"]))
                self.assertIn("참고 바이트 한도", " ".join(over["warnings"]))
                self.assertIn("특기사항 칸 없이 실적을 입력", " ".join(over["warnings"]))
                self.assertNotIn("봉사활동 특기사항", within["metrics"]["resolved_limit_label"])

    def test_private_education_pattern_excludes_instructor_fee(self) -> None:
        positive = analyze("OO학원 강사의 지도를 받음. 과외를 받아.")
        self.assertIn("학원 강사 등 사교육·외부활동 후보", positive["signals"]["prohibited"])

        for text in (
            "강사료 지급 기준을 조사하는 경제 프로젝트를 수행함.",
            "학원 밀집 지역의 상권을 지도로 분석함.",
        ):
            with self.subTest(text=text):
                result = analyze(text, field="subject")
                self.assertNotIn("학원 강사 등 사교육·외부활동 후보", result["signals"]["prohibited"])

    def test_unreviewed_rules_warn_but_reviewed_2026_rules_do_not(self) -> None:
        reviewed_rules = load_year_rules("2026")
        self.assertNotIn("미검토 초안", " ".join(analyze("자료를 분석함.", rules=reviewed_rules)["warnings"]))
        unreviewed_rules = dict(reviewed_rules)
        unreviewed_rules["school_year"] = "2027"
        unreviewed_rules["reviewed"] = False
        warnings = " ".join(analyze("자료를 분석함.", rules=unreviewed_rules)["warnings"])
        self.assertIn("2027 분석 규칙은 이전 학년도에서 복사된 미검토 초안입니다.", warnings)

    def test_creative_condition_candidates_are_flagged_without_treating_them_as_automatic_bans(self) -> None:
        result = analyze(
            "학교 밖 기관의 자율동아리 활동과 학교스포츠클럽, 청소년단체 활동을 입력함.",
            field="creative",
        )
        warnings = " ".join(result["warnings"])
        self.assertIn("창체의 영역·입력 조건", warnings)
        self.assertEqual(
            result["signals"]["creative_conditions"],
            ["학교 밖 활동", "자율동아리", "학교스포츠클럽", "청소년단체활동"],
        )
        self.assertEqual(result["signals"]["prohibited_2026"], [])

    def test_reference_limit_is_field_specific_without_neis_equivalence_claim(self) -> None:
        result = analyze("가" * 301, field="behavior")
        warnings = " ".join(result["warnings"])
        self.assertIn("참고 바이트 한도", warnings)
        self.assertIn("실제 NEIS 입력값은 별도 확인 필요", warnings)
        self.assertEqual(result["metrics"]["neis_bytes"], 903)
        self.assertEqual(result["metrics"]["default_neis_byte_limit"], 900)
        self.assertIn("actual NEIS entry behavior", result["metrics"]["limit_contract"])

    def test_subject_limit_allows_500_korean_characters(self) -> None:
        result = analyze("가" * 500, field="subject")
        warnings = " ".join(result["warnings"])
        self.assertNotIn("참고 바이트 한도", warnings)

    def test_context_specific_limits_and_warnings_are_resolved(self) -> None:
        rules = load_year_rules("2026")
        service = analyze(
            "자료를 비교함.", field="creative", grade=2, area="service", rules=rules
        )
        self.assertIn("봉사활동 영역은 2026학년도 3학년에만 있음", " ".join(service["warnings"]))
        self.assertIn("2학년 봉사활동 실적 활동내용(실적별)", service["metrics"]["resolved_limit_label"])
        self.assertIn("객관적 내용", " ".join(service["warnings"]))

        common = analyze("가" * 300, field="subject", subject_type="common", rules=rules)
        self.assertIn("공통과목 1·2 합산", common["metrics"]["resolved_limit_label"])
        self.assertIn("한 텍스트만 확인", " ".join(common["warnings"]))

        vocational = analyze("자료를 비교함.", field="subject", subject_type="vocational", rules=rules)
        self.assertIn("전공실무과목 학기별", vocational["metrics"]["resolved_limit_label"])

    def test_common_course_combined_bytes_are_checked(self) -> None:
        result = analyze(
            "가" * 300,
            field="subject",
            subject_type="common",
            combine_with_text="나" * 201,
            rules=load_year_rules("2026"),
        )
        self.assertEqual(1503, result["metrics"]["combined_neis_bytes"])
        self.assertIn("합산 참고 바이트 한도", " ".join(result["warnings"]))
        self.assertNotIn("한 텍스트만 확인", " ".join(result["warnings"]))

    def test_batch_repetition_thresholds_with_synthetic_tsv(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "synthetic.tsv"
            repeated = ["자료 비교 분석 결과를 정리하여 역량을 보임." for _ in range(4)]
            varied = [f"서로다른{i} 관찰 내용을 기록하여 마무리{i}함." for i in range(8)]
            path.write_text("id\t초안\n" + "\n".join(f"{i}\t{text}" for i, text in enumerate(repeated + varied)), encoding="utf-8")
            texts = read_batch_tsv(path)
        result = analyze_batch(
            texts,
            field="subject",
            target_chars=None,
            rules=load_year_rules("2026"),
            grade=None,
            subject_type="elective",
            area=None,
        )
        warnings = " ".join(result["batch_warnings"])
        self.assertIn("첫 3어절", warnings)
        self.assertIn("마지막 서술어", warnings)
        self.assertIn("역량을 보임", warnings)
        self.assertIn("구조 유형(S1–S10)", result["notes"][0])

    def test_batch_repetition_below_threshold_has_no_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "synthetic.tsv"
            rows = [f"시작{i} 자료{i} 비교{i} 결과를 정리하여 마침{i}." for i in range(12)]
            path.write_text("draft\n" + "\n".join(rows), encoding="utf-8")
            texts = read_batch_tsv(path)
        result = analyze_batch(
            texts,
            field="other",
            target_chars=None,
            rules=load_year_rules("2026"),
            grade=None,
            subject_type="elective",
            area=None,
        )
        self.assertEqual([], result["batch_warnings"])

    def test_batch_under_ten_rows_skips_repetition_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "synthetic.tsv"
            path.write_text("초안\n" + "\n".join(["같은 첫 세어절 역량을 보임."] * 9), encoding="utf-8")
            texts = read_batch_tsv(path)
        result = analyze_batch(
            texts,
            field="other",
            target_chars=None,
            rules=load_year_rules("2026"),
            grade=None,
            subject_type="elective",
            area=None,
        )
        self.assertEqual([], result["batch_warnings"])
        self.assertIn("10명 이상", " ".join(result["notes"]))

    def test_mixed_unicode_input_uses_documented_codepoint_and_utf8_contract(self) -> None:
        result = analyze("가A1 !\n🙂가", field="other")
        metrics = result["metrics"]
        self.assertEqual(metrics["unicode_characters"], 9)
        self.assertEqual(metrics["characters_without_whitespace"], 7)
        self.assertEqual(metrics["utf8_bytes"], 18)
        self.assertIn("code points", metrics["count_contract"])
        self.assertIn("UTF-8", metrics["byte_contract"])

    def test_target_length_must_be_positive(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            positive_int("0")
        with self.assertRaises(argparse.ArgumentTypeError):
            positive_int("not-a-number")

    def test_repeated_generic_evaluation_and_connective_chains_are_flagged(self) -> None:
        result = analyze(
            "자료를 조사하며 비교하고 해석하여 표로 정리해서 분석 역량을 보임. "
            "결론을 작성하며 설명하고 수정하여 보완해서 문제 해결 능력을 보임.",
            field="subject",
        )
        warnings = " ".join(result["warnings"])
        self.assertIn("추상 평가를 반복", warnings)
        self.assertIn("연결어가 연속", warnings)

    def test_missing_file_has_actionable_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "UTF-8 텍스트 파일을 읽을 수 없습니다"):
            read_utf8_text(Path("missing-record.txt"))

    def test_active_guideline_requires_a_same_year_rule_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            guidelines = root / "references" / "guidelines"
            versions = guidelines / "versions"
            versions.mkdir(parents=True)
            archive = versions / "2027_2027-02-01.md"
            archive.write_text("# 2027 기재요령\n", encoding="utf-8")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            (guidelines / "current.md").write_bytes(archive.read_bytes())
            (guidelines / "current.index.md").write_text(
                f"<!-- active_version=2027_2027-02-01 sha256={digest} -->\n",
                encoding="utf-8",
            )
            (guidelines / "manifest.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "active_version": "2027_2027-02-01",
                        "versions": {
                            "2027_2027-02-01": {
                                "school_year": "2027",
                                "archive_path": "references/guidelines/versions/2027_2027-02-01.md",
                                "sha256": digest,
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "2027.*규칙 파일"):
                active_rule_context(root)

    def make_summary_only_root(self, temp: str) -> Path:
        """원문 변환본 없이 요약·검사 규칙·스크립트만 있는 스킬 폴더(배포본과 같은 구성)를 만든다."""
        root = Path(temp) / "skill"
        for directory in ("guidelines", "guidelines-middle"):
            source = SKILL_ROOT / "references" / directory
            target = root / "references" / directory
            (target / "analyzer-rules").mkdir(parents=True)
            shutil.copy2(source / "summary.md", target / "summary.md")
            shutil.copy2(source / "analyzer-rules" / "2026.json", target / "analyzer-rules" / "2026.json")
        (root / "scripts").mkdir()
        for name in ("analyze_record.py", "update_guidelines.py"):
            shutil.copy2(SKILL_ROOT / "scripts" / name, root / "scripts" / name)
        return root

    def test_summary_basis_is_used_when_no_original_is_registered(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.make_summary_only_root(temp)
            for level in ("high", "middle"):
                with self.subTest(level=level):
                    context = active_rule_context(root, level)
                    self.assertEqual("summary", context["basis"])
                    self.assertEqual("이 도구가 정리한 요약 기준(원문 미등록, 원문과 직접 대조하지 않음)", context["basis_note"])
                    self.assertIsNone(context["active_version"])
                    self.assertEqual("2026", context["school_year"])
                    self.assertEqual("2026-02-12", context["revision_date"])
                    self.assertEqual(level, context["school_level"])

    def test_cli_states_summary_basis_without_original(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.make_summary_only_root(temp)
            script = root / "scripts" / "analyze_record.py"

            def run(*args: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run(
                    [sys.executable, str(script), *args],
                    text=True, encoding="utf-8", capture_output=True, check=False,
                )

            human = run("--field", "behavior", "--text", "가" * 301)
            self.assertEqual(0, human.returncode, human.stderr)
            # 교사가 바로 알아볼 수 있게: 누가 정리한 요약인지, 바탕이 된 원문의 학년도·개정일, 원문과 대조하지 않았다는 사실.
            self.assertIn(
                "기재요령 기준: 이 도구가 정리한 요약 기준(교육부 2026학년도 학교생활기록부 기재요령(고등학교), 2026년 2월 12일 개정판 바탕)",
                human.stdout,
            )
            self.assertIn("원문과 직접 대조하지 않았습니다", human.stdout)
            self.assertNotIn("원문 미등록, 요약 기준", human.stdout)
            self.assertIn("참고 바이트 한도를 3Byte 초과", human.stdout)
            middle = run("--school-level", "middle", "--field", "free_semester", "--text", "자료를 비교함.", "--json")
            self.assertEqual(0, middle.returncode, middle.stderr)
            data = json.loads(middle.stdout)
            self.assertEqual("summary", data["guideline"]["basis"])
            self.assertEqual(3000, data["metrics"]["default_neis_byte_limit"])

    def test_registered_original_is_verified_and_a_wrong_hash_is_still_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.make_summary_only_root(temp)
            guidelines = root / "references" / "guidelines"
            (guidelines / "versions").mkdir()
            archive = guidelines / "versions" / "2026_2026-02-12.md"
            archive.write_text("# 2026 기재요령\n", encoding="utf-8")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            (guidelines / "current.md").write_bytes(archive.read_bytes())
            (guidelines / "current.index.md").write_text(
                f"<!-- active_version=2026_2026-02-12 sha256={digest} -->\n", encoding="utf-8"
            )
            manifest = {
                "schema_version": 1,
                "active_version": "2026_2026-02-12",
                "versions": {
                    "2026_2026-02-12": {
                        "school_year": "2026",
                        "revision_date": "2026-02-12",
                        "archive_path": "references/guidelines/versions/2026_2026-02-12.md",
                        "sha256": digest,
                    }
                },
            }
            (guidelines / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            context = active_rule_context(root)
            self.assertEqual("original", context["basis"])
            self.assertEqual("2026_2026-02-12", context["active_version"])
            (guidelines / "current.md").write_text("# 변조\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "current.md가 활성 보관 파일과 일치하지 않습니다"):
                active_rule_context(root)

    def test_missing_original_and_missing_summary_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.make_summary_only_root(temp)
            (root / "references" / "guidelines" / "summary.md").unlink()
            with self.assertRaisesRegex(ValueError, "기재요령 요약이 없습니다"):
                active_rule_context(root)

    def test_year_rules_are_loaded_from_structured_json(self) -> None:
        rules = load_year_rules("2026")
        self.assertEqual("2026", rules["school_year"])
        self.assertEqual(1500, rules["field_neis_limits"]["subject"]["bytes"])
        self.assertEqual(1500, rules["field_limits_v2"]["subject"]["common_combined"]["bytes"])
        self.assertIn("공인어학시험", rules["prohibited_patterns"])

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rule_dir = root / "references" / "guidelines" / "analyzer-rules"
            rule_dir.mkdir(parents=True)
            (rule_dir / "2027.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "school_year": "2027",
                        "field_neis_limits": {
                            "subject": {"korean_characters": 400, "bytes": 1200}
                        },
                        "prohibited_patterns": {
                            "테스트 후보": {"pattern": "TEST", "ignore_case": True}
                        },
                    }
                ),
                encoding="utf-8",
            )
            future_rules = load_year_rules("2027", root)
            self.assertEqual(1200, future_rules["field_neis_limits"]["subject"]["bytes"])
            self.assertIsNotNone(future_rules["prohibited_patterns"]["테스트 후보"].search("test"))

    def test_hanja_exam_simple_donation_and_match_spans(self) -> None:
        result = analyze(
            "한자능력검정 2급을 취득했다. ① 물품 기부를 통해 나눔을 실천함.",
            field="creative",
        )
        prohibited = result["signals"]["prohibited"]
        self.assertIn("공인어학시험", prohibited)
        self.assertIn("단순 기부", prohibited)
        warnings = " ".join(result["warnings"])
        self.assertIn("명사형 어미", warnings)
        self.assertIn("특수문자", warnings)
        matches = result["signals"]["matches"]
        matched_labels = {item["label"] for item in matches}
        self.assertIn("공인어학시험", matched_labels)
        self.assertIn("단순 기부", matched_labels)
        self.assertIn("명사형 종결 미준수", matched_labels)
        self.assertIn("특수문자·번호 기호", matched_labels)
        hanja_match = next(item for item in matches if item["label"] == "공인어학시험")
        self.assertEqual(1, hanja_match["sentence_index"])
        self.assertIn("한자능력검정", hanja_match["matched"])

    def test_compare_before_after_tracks_delta_and_resolved_warnings(self) -> None:
        comparison = compare_before_after(
            "토익 850점을 취득하여 영어 독해 역량이 뛰어남.",
            "영어 기사 자료의 출처를 비교하고 핵심 주장을 요약하여 보고서를 작성함.",
            field="subject",
            rules=load_year_rules("2026"),
        )
        self.assertGreater(comparison["delta"]["neis_bytes"], 0)
        resolved = " ".join(comparison["resolved_warnings"])
        self.assertIn("공인어학시험", resolved)
        self.assertEqual([], comparison["new_warnings"])

    def test_batch_csv_cp949_xlsx_and_similarity_detection(self) -> None:
        import zipfile

        with tempfile.TemporaryDirectory() as temp:
            csv_path = Path(temp) / "batch.csv"
            csv_path.write_text("번호,초안\n1,자료를 비교하고 분석함.\n2,실험 오차를 검증함.\n", encoding="cp949")
            self.assertEqual(["자료를 비교하고 분석함.", "실험 오차를 검증함."], read_batch_file(csv_path))

            xlsx_path = Path(temp) / "batch.xlsx"
            shared_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                '<si><t>초안</t></si>'
                '<si><t>자료를 비교하고 보고서를 작성함.</t></si>'
                '</sst>'
            )
            sheet_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                '<sheetData>'
                '<row r="1"><c r="A1" t="s"><v>0</v></c></row>'
                '<row r="2"><c r="A2" t="s"><v>1</v></c></row>'
                '<row r="3"><c r="A3" t="inlineStr"><is><t>실험 결과를 수정하고 보완함.</t></is></c></row>'
                '</sheetData>'
                '</worksheet>'
            )
            with zipfile.ZipFile(xlsx_path, "w") as zf:
                zf.writestr("xl/sharedStrings.xml", shared_xml)
                zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
            self.assertEqual(
                ["자료를 비교하고 보고서를 작성함.", "실험 결과를 수정하고 보완함."],
                read_batch_file(xlsx_path),
            )

        pairs = find_similar_pairs(
            [
                "통계 자료의 출처를 비교하고 표본의 한계를 분석하여 보고서를 작성함.",
                "통계 자료의 출처를 비교하고 표본의 한계를 분석하여 보고서를 제출함.",
                "실험 과정에서 온도 변수를 통제해 재측정하고 오차 원인을 설명함.",
            ]
        )
        self.assertEqual(1, len(pairs))
        self.assertEqual((2, 3), (pairs[0]["row_a"], pairs[0]["row_b"]))


if __name__ == "__main__":
    unittest.main()
