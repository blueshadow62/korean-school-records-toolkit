#!/usr/bin/env python3

import json
import unittest
from pathlib import Path


SKILL_TEXT = (Path(__file__).parents[1] / "SKILL.md").read_text(encoding="utf-8")
STRUCTURE_TEXT = (Path(__file__).parents[1] / "references" / "sentence-structures.md").read_text(encoding="utf-8")
SKELETON_TEXT = (Path(__file__).parents[1] / "references" / "output-skeleton.md").read_text(encoding="utf-8")
WRITING_QUALITY = json.loads(
    (Path(__file__).parents[1] / "references" / "writing-quality.json").read_text(encoding="utf-8")
)


class SkillIntegrationContractTests(unittest.TestCase):
    def test_general_count_requests_are_routed_to_the_bundled_count_skill(self) -> None:
        self.assertIn("일반 글자 수 요청에는 `korean-character-count`", SKILL_TEXT)

    def test_final_record_review_names_the_counting_skill(self) -> None:
        self.assertIn("korean-character-count", SKILL_TEXT)
        self.assertIn("analyze_record.py", SKILL_TEXT)

    def test_final_review_recounts_without_spell_dependency(self) -> None:
        self.assertIn("최종본을 `analyze_record.py`로 검사", SKILL_TEXT)

    def test_achievement_standards_reference_is_curriculum_basis_only(self) -> None:
        self.assertIn("achievement-standards/index.md", SKILL_TEXT)
        self.assertIn("교과별 성취수준 자료는 `curriculum_basis` 등급으로만 사용한다", SKILL_TEXT)
        self.assertIn("학생의 실제 성취를 이 자료로 새로 만들거나 단정하지 않으며", SKILL_TEXT)

    def test_generation_is_default_and_precedes_mechanical_checks(self) -> None:
        self.assertIn("생성 요청은 학생 자료 기반 초안 생성을 기본", SKILL_TEXT)
        self.assertLess(SKILL_TEXT.index("초안을 먼저 만들고"), SKILL_TEXT.index("`scripts/analyze_record.py`"))

    def test_four_internal_evidence_modes_preserve_generation_without_fact_invention(self) -> None:
        for mode in ("2. A:", "3. B:", "4. C:", "5. D:"):
            self.assertIn(mode, SKILL_TEXT)
        self.assertIn("A–D는 사용자 선택지가 아니라 학생별 생성 범위를 정하는 내부 분류", SKILL_TEXT)
        self.assertIn("`생성 불가`만으로 끝내지 않는다", SKILL_TEXT)
        self.assertIn("확인되지 않은 발표·보고서·리더십·수상·성과는 추가하지 않는다", SKILL_TEXT)

    def test_evidence_priority_and_lens_limits_are_explicit(self) -> None:
        self.assertIn("teacher_observation`, 검토된 `student_product`, 확인된 `assessment_result`", SKILL_TEXT)
        self.assertIn("학생의 실제 활동·역량보다 우선하지 않으며", SKILL_TEXT)

    def test_sentence_level_source_types_limit_claims(self) -> None:
        for source in ("teacher_observation", "student_product", "student_self_report", "assessment_result", "shared_class_context", "curriculum_basis", "supporting_lens"):
            self.assertIn(source, SKILL_TEXT)
        self.assertIn("결과물을 교사 관찰로, 자기보고를 지속 행동·태도로 확대하지 않는다", SKILL_TEXT)
        self.assertIn("참여 사실이 확인된 경우에만 개인 문장", SKILL_TEXT)

    def test_internal_modes_are_automatic_and_user_labels_are_safe(self) -> None:
        self.assertIn("사용자가 모드를 지정하지 않아도 자동 판정", SKILL_TEXT)
        self.assertIn("사용자에게 모드 선택을 묻지 않는다", SKILL_TEXT)
        self.assertIn("일반 생성·첨삭·엑셀 응답에는 A–D 코드나 내부 분류명을 표시하지 않는다", SKILL_TEXT)
        self.assertIn("A는 `[세특 초안]`, B는 `[세특 초안]`", SKELETON_TEXT)
        self.assertIn("C는 `[세특 초안]`과 `교사 확인 사항`", SKELETON_TEXT)
        self.assertIn("학생별 최소 정보가 없으면 C가 아니라 D", SKILL_TEXT)
        self.assertIn("[학생별 사실 미확인 — 그대로 입력하지 않는 작성 후보]", SKILL_TEXT)
        self.assertIn("D는 반드시", SKILL_TEXT)

    def test_generation_instruction_does_not_repeat_internal_codes(self) -> None:
        self.assertIn("생성 지시에서 사용자가 A–D 코드나 하향을 언급해도 내부 판정 공개 요청이 아니므로", SKILL_TEXT)
        self.assertIn("그 코드를 인용·반복하거나 판정 결과로 공개하지 않는다", SKILL_TEXT)

    def test_general_language_replaces_internal_codes(self) -> None:
        for phrase in (
            "현재 자료만으로는 요청한 수준의 완성형 세특을 작성하기 어렵습니다.",
            "학생별 근거가 확인되지 않아 완성형 기록은 작성하지 않았습니다.",
            "현재 확인된 자료 범위에서 보수적으로 작성했습니다.",
            "추가 관찰 자료가 확인되면 내용을 보강할 수 있습니다.",
        ):
            self.assertIn(phrase, SKELETON_TEXT)
        self.assertIn("추가 확인 필요를 일반 언어로 설명한다(문장 예는 [output-skeleton.md](references/output-skeleton.md))", SKILL_TEXT)
        self.assertIn("D의 필수 경고 두 문장은 이 문장들로 대신하지 않는다", SKELETON_TEXT)

    def test_explicit_diagnostic_request_is_the_only_code_disclosure_exception(self) -> None:
        self.assertIn("자동 판정 결과·근거 또는 스킬 검증을 명시적으로 요청한 경우에만", SKILL_TEXT)
        self.assertIn("내부 A–D를 별도로 보고할 수 있다", SKILL_TEXT)

    def test_generation_instruction_and_diagnostic_request_are_distinguished(self) -> None:
        self.assertIn("A–D 코드나 하향을 언급해도 내부 판정 공개 요청이 아니므로", SKILL_TEXT)
        self.assertIn("자동 판정 결과·근거 또는 스킬 검증", SKILL_TEXT)

    def test_excel_hides_codes_except_in_explicit_diagnostic_sheet(self) -> None:
        self.assertIn("세특 초안·일반 검토 열, 사용자 요약·경고 문구, 파일명·시트명", SKILL_TEXT)
        self.assertIn("별도 진단 시트에 코드를 기록할 수 있다", SKILL_TEXT)

    def test_diagnostic_sheet_is_the_only_place_for_codes_in_skill_and_skeleton(self) -> None:
        # SKILL.md와 응답 골격이 진단 시트의 코드 허용 범위를 같게 말해야 한다.
        self.assertIn("별도 진단 시트에 코드를 기록할 수 있다", SKILL_TEXT)
        excel = SKELETON_TEXT.split("## 엑셀 일괄 출력 골격", 1)[1]
        main_table, diagnostic = excel.split("[진단 시트 — 요청 시에만 추가]", 1)
        main_header = next(line for line in main_table.splitlines() if line.startswith("| 학년"))
        diagnostic_header = next(line for line in diagnostic.splitlines() if line.startswith("| 학년"))
        self.assertNotIn("내부 판정", main_header)
        self.assertIn("| 내부 판정 |", diagnostic_header)
        # 자리표시자 안의 |는 열 구분자로 읽혀 표가 깨지므로, 자료 행의 칸 수가 머리글과 같아야 한다.
        diagnostic_row = next(line for line in diagnostic.splitlines() if line.startswith("| [학년]"))
        self.assertEqual(diagnostic_header.count("|"), diagnostic_row.count("|"))
        self.assertIn("코드는 이 진단 시트의 `내부 판정` 열에만 쓴다", SKELETON_TEXT)
        self.assertIn("내부 판정 보고서나 스킬 검증을 명시적으로 요청했을 때만 만든다", SKELETON_TEXT)
        self.assertIn("초안 열, 교사 확인 열, 사용자 요약·경고 문구, 파일명·시트명에는 요청이 있어도 코드를 쓰지 않는다", SKELETON_TEXT)
        self.assertNotIn("진단 시트, 파일명·시트명 어디에도", SKELETON_TEXT)

    def test_every_skeleton_table_row_has_header_cell_count(self) -> None:
        # 자리표시자 안의 |는 열 구분자로 읽혀 표가 깨진다. 응답 골격의 모든 표에서 각 행의 칸 수가 머리글과 같아야 한다.
        header = None
        tables = 0
        for line in SKELETON_TEXT.splitlines():
            if not line.startswith("|"):
                header = None
                continue
            if header is None:
                header = line
                tables += 1
                continue
            with self.subTest(row=line):
                self.assertEqual(header.count("|"), line.count("|"))
        self.assertGreaterEqual(tables, 3)

    def test_intake_template_defers_evidence_threshold_to_skill(self) -> None:
        # 근거 범위의 기준은 SKILL.md A–D 하나다. 입력 서식이 별도 문턱을 두면 B 근거(소감문 등)만 있는 학생이 D로 떨어진다.
        intake = (Path(__file__).parents[1] / "references" / "intake-template.md").read_text(encoding="utf-8")
        fields = intake.split("## 필수·선택 필드", 1)[1]
        self.assertIn("B: 보고서·활동지·수행평가·소감문·발표 자료 등 제한된 학생별 근거만 있으면", SKILL_TEXT)
        self.assertIn("이 서식은 초안을 쓸 수 있는 근거의 문턱을 따로 두지 않는다", fields)
        self.assertIn("[SKILL.md](../SKILL.md) 「내부 근거 판정 A–D」가 정한다", fields)
        self.assertIn("학생 소감·자기평가만 있어도 그 기준에 따라 자료 범위의 보수적 초안을 쓸 수 있다", fields)
        self.assertNotIn("최소 하나", fields)
        self.assertNotIn("필수 필드", fields)
        # 행특에는 과목·활동명이 없으므로 빈 값이어도 서식이 성립해야 한다.
        self.assertIn("행특에는 이 필드가 없다", fields)
        self.assertIn("- 과목·활동명: [과목명 또는 활동명. 행특은 비워 둔다]", intake)

    def test_unmarked_teacher_memo_counts_as_observation_within_limits(self) -> None:
        # 교사는 메모에 '관찰함'을 붙이지 않는다. 표지를 요구하면 자기 수업에서 본 행동에도 문장마다 확인 표시가 붙는다.
        # 넓히는 것은 누가 보았는지의 인정 범위이므로, 제외 대상과 기존 안전 규칙이 그대로 있는지 함께 본다.
        procedure = SKILL_TEXT.split("## 작성 절차", 1)[1].split("### 내부 근거 판정 A–D", 1)[0]
        self.assertIn("'관찰함'·'확인함' 같은 표지가 없어도 `teacher_observation`으로 본다", procedure)
        self.assertIn("표지가 없다는 이유로 직접 관찰 여부를 묻거나, 확인 수준을 낮추거나, `[확인 필요]`를 붙이지 않는다", procedure)
        self.assertIn("메모에 적힌 것보다 강한 해석이나 메모에 없는 사실을 허용하지 않는다", procedure)
        for excluded in (
            "전해 들은 서술(`~했다고 한다`, 다른 교사·학생·보호자에게 들은 내용): 초안에 사실로 쓰는 대신 교사 확인 사항에 적는다",
            "학생이 쓴 글을 옮긴 것(소감문·자기평가·활동지의 자기 서술): `student_self_report`",
            "교사가 볼 수 없는 것(학생의 내면·의도·가정 사정, 교외나 다른 교사의 수업처럼 교사가 없던 자리의 일): 교사 관찰로 쓰지 않는다",
            "행동 없이 평가·인상으로 된 서술(`성실함`, `리더십 있음`): 관찰 사실이 아닌 판단이므로 근거가 되는 행동을 교사 확인 사항으로 요청한다",
            "누가 보았는지 문맥으로 알 수 없는 서술",
        ):
            with self.subTest(excluded=excluded):
                self.assertIn(excluded, procedure)
        self.assertIn("결과물을 교사 관찰로, 자기보고를 지속 행동·태도로 확대하지 않는다", SKILL_TEXT)
        self.assertIn("학생이나 보호자가 작성한 문장을 교사 관찰 기록처럼 사용하지 않는다", SKILL_TEXT)
        self.assertIn("서식 없는 교사 메모의 출처는 아래 「작성 절차」를 따르며", SKILL_TEXT)
        # 입력 서식은 표지를 요구하지 않고, 인정 범위는 SKILL.md 한 곳을 가리킨다.
        intake = (Path(__file__).parents[1] / "references" / "intake-template.md").read_text(encoding="utf-8")
        mapping = intake.split("## 출처 유형 매핑 규칙", 1)[1].split("## 필수·선택 필드", 1)[0]
        self.assertIn("[SKILL.md](../SKILL.md) 「작성 절차」가 정한다", mapping)
        self.assertNotIn("명시한 부분만", intake)
        self.assertNotIn("명시한 문장만", intake)
        self.assertIn("'관찰함'·'확인함'은 붙이지 않아도 된다", intake)

    def test_requested_mode_cannot_override_evidence_strength(self) -> None:
        self.assertIn("지정하더라도 근거 수준보다 높게 적용하지 않는다", SKILL_TEXT)
        self.assertIn("근거 없이 완성본·A·발표 수행·다른 학생과 같은 활동을 요청해도", SKILL_TEXT)
        self.assertIn("확인된 자료 범위로 자동 조정", SKILL_TEXT)

    def test_questions_seek_facts_without_blocking_generation(self) -> None:
        self.assertIn("완성형 사실의 내용이 크게 달라지고 입력만으로 판단할 수 없으며", SKILL_TEXT)
        self.assertIn("실제 발표 수행 여부, 결과물의 개인 귀속", SKILL_TEXT)
        self.assertIn("더 풍부한 문장을 만들기 위한 질문은 하지 않으며", SKILL_TEXT)
        self.assertIn("현재 근거로 가능한 보수적 초안", SKILL_TEXT)

    def test_batch_rows_are_classified_independently_without_mode_codes(self) -> None:
        self.assertIn("엑셀·표 일괄 작업에서는 각 행을 독립 판정", SKILL_TEXT)
        self.assertIn("학생별 질문으로 중단하지 않는다", SKILL_TEXT)
        self.assertIn("세특 초안·일반 검토 열, 사용자 요약·경고 문구, 파일명·시트명", SKILL_TEXT)
        self.assertIn("별도 검토 열·검토 시트", SKILL_TEXT)

    def test_ambiguous_presentation_material_stays_within_material_evidence(self) -> None:
        self.assertIn("결과물을 교사 관찰로, 자기보고를 지속 행동·태도로 확대하지 않는다", SKILL_TEXT)
        self.assertIn("발표 원고·자료의 구성은 사용할 수 있지만 실제 발표 수행은 교사 확인 전까지 제외한다", SKILL_TEXT)
        self.assertIn("실제 발표 수행 여부", SKILL_TEXT)

    def test_d_mode_blocks_finished_student_claims(self) -> None:
        d_item = SKILL_TEXT.split("5. D:", 1)[1].split("\n", 1)[0]
        self.assertIn("학생별 활동·관찰·결과물이 없으면 완성형 기록을 생성하지 않는다", d_item)
        self.assertIn("학생을 주어로 하는 완성형 사실 서술을 출력하지 않으며", d_item)
        self.assertIn("대괄호 기반 작성 틀·표현 조각·관찰 포인트·교사 확인 질문만 제공", d_item)
        self.assertIn("경고를 붙여도 예시나 가정의 활동·성과·역량 문장을 재출력하지 않는다", d_item)
        self.assertIn("[학생별 사실 미확인 — 그대로 입력하지 않는 작성 후보]", d_item)
        self.assertIn("학생별 관찰·결과가 확인되지 않았으므로 완성형 세특을 생성하지 않습니다.", d_item)
        self.assertIn("`문장만` 요청해도 이 경고를 생략하지 않는다", d_item)

    def test_example_only_input_is_not_student_evidence(self) -> None:
        self.assertIn("학생별 사실 확인 전의 완성 예시는 문체 참고일 뿐 근거가 아니다", SKILL_TEXT)
        self.assertIn("이름·성별·과목·주제·일부 명사만 바꾸어 재출력하지 않고", SKILL_TEXT)
        self.assertIn("예시에서는 관찰 항목과 확인 질문만 추출한다", SKILL_TEXT)

    def test_real_student_evidence_replaces_example_text(self) -> None:
        self.assertIn("실제 `teacher_observation`, `student_product`, `assessment_result`가 제공되면", SKILL_TEXT)
        self.assertIn("예시가 아닌 그 근거만으로 새 문장을 구성한다", SKILL_TEXT)

    def test_d_mode_uses_the_required_nonfinal_warning(self) -> None:
        self.assertIn("학생별 관찰·결과가 확인되지 않았으므로 완성형 세특을 생성하지 않습니다.", SKILL_TEXT)

    def test_output_section_requires_reading_the_skeleton_first(self) -> None:
        section = SKILL_TEXT.split("## 출력과 점검", 1)[1]
        self.assertTrue(
            section.lstrip().startswith(
                "초안·첨삭·작성 지원으로 답하기 전에는 반드시 [output-skeleton.md](references/output-skeleton.md)를 읽고 그 골격을 따른다."
            )
        )
        self.assertIn("응답 골격·D 판정 작성 틀 | [output-skeleton.md](references/output-skeleton.md)", SKILL_TEXT)
        self.assertIn("SKILL.md는 초안·첨삭·작성 지원으로 답하기 전에 이 문서를 읽게 하며", SKELETON_TEXT)
        self.assertIn("생성과 검사를 함께 요청한 경우 검사가 초안 생성을 대신하지 않으며", section)
        self.assertIn("분석·점검만 요청한 경우에는 초안을 새로 만들지 않는다", section)

    def test_achievement_level_letters_are_assessment_data_not_internal_codes(self) -> None:
        # 내부 근거 등급 A–D와 성취수준 A–E가 같은 글자를 쓰므로, 교사가 말한 성취수준은 평가 결과 자료로 구분한다.
        code_rule = next(line for line in SKILL_TEXT.splitlines() if "A–D 코드나 내부 분류명을 표시하지 않는다" in line)
        self.assertIn(
            "교사가 말한 `성취수준 A`, `성취도 B`처럼 성취수준·성취도를 가리키는 글자는 "
            "내부 등급 언급이 아니라 평가 결과(`assessment_result`) 자료로 다룬다.",
            code_rule,
        )

    def test_structure_code_rule_is_stated_once(self) -> None:
        self.assertEqual(1, STRUCTURE_TEXT.count("구조 코드는 내부 계획에만 사용하고 결과에 노출하지 않는다"))

    def test_each_consolidated_rule_appears_once_in_skill(self) -> None:
        for phrase in (
            "학생을 주어로 하는 완성형 사실 서술을 출력하지 않",
            "A–D 코드나 내부 분류명을 표시하지 않는다",
            "세특 초안·일반 검토 열, 사용자 요약·경고 문구, 파일명·시트명",
            "[학생별 사실 미확인 — 그대로 입력하지 않는 작성 후보]",
            "별도 진단 시트에 코드를 기록할 수 있다",
            "내부 등급 언급이 아니라 평가 결과(`assessment_result`) 자료로 다룬다",
            "같은 표지가 없어도 `teacher_observation`으로 본다",
        ):
            with self.subTest(phrase=phrase):
                self.assertEqual(1, SKILL_TEXT.count(phrase))

    def test_safety_critical_failures_override_the_repeat_threshold(self) -> None:
        self.assertIn("한 번만 확인되어도 즉시 수정하는 안전 오류", SKILL_TEXT)
        self.assertIn("문체·어미·표현 다양성 문제는 독립 사례 2회 이상 재현될 때 수정", SKILL_TEXT)

    def test_evidence_driven_sentence_structures_cover_ten_types(self) -> None:
        for structure_id in range(1, 11):
            self.assertIn(f"S{structure_id}.", STRUCTURE_TEXT)
        self.assertIn("가장 구체적이고 확인 수준이 높은 핵심 근거", STRUCTURE_TEXT)
        self.assertIn("구조 코드는 내부 계획에만 사용하고 결과에 노출하지 않는다", SKILL_TEXT)
        self.assertIn("sentence-structures.md", SKILL_TEXT)

    def test_structure_selection_rejects_random_rotation_and_synonym_swaps(self) -> None:
        self.assertIn("무작위 순환 배정이나 동의어 교체만으로 다양화하지 않는다", STRUCTURE_TEXT)
        self.assertIn("근거가 하나뿐이면 복잡한 성장 서사를 만들지 않는다", STRUCTURE_TEXT)
        self.assertIn("결과물만 있는 B 모드는 S4를 사용해도 교사 관찰로 확대하지 않으며", STRUCTURE_TEXT)

    def test_abstract_competency_endings_require_observable_behavior(self) -> None:
        self.assertIn("추상 명사는 대응하는 행동이 먼저 드러나고", STRUCTURE_TEXT)
        self.assertIn("행동만으로 충분하면 `역량을 보임`, `능력을 보임`, `과정을 드러냄`을 덧붙이지 않는다", STRUCTURE_TEXT)

    def test_large_batches_have_review_warnings_not_forced_rewrites(self) -> None:
        self.assertIn("학생이 10명 이상이면", STRUCTURE_TEXT)
        self.assertIn("첫 3어절 또는 마지막 서술어가 25%를 넘거나", STRUCTURE_TEXT)
        self.assertIn("한 구조 유형이 40%를 넘거나", STRUCTURE_TEXT)
        self.assertIn("중 하나가 20%를 넘으면 검토 경고", STRUCTURE_TEXT)
        self.assertIn("이 기준은 재작성 명령이 아니며", STRUCTURE_TEXT)

    def test_factuality_and_source_strength_precede_variety(self) -> None:
        self.assertIn(
            "학생별 사실 → 출처의 표현 강도 → 실제 수업 맥락 → 성취기준 연결 → 기재요령 → 문장 다양성",
            SKILL_TEXT,
        )
        self.assertIn("다양성을 위해 입력에 없는 질문·발표·피드백·협업·추가 탐구·진로 연계·성장·높은 성취·지속적 태도를 만들지 않는다", STRUCTURE_TEXT)
        self.assertIn("예시 자료에서는 전개 순서, 사실·해석의 연결 방식, 어휘, 표현 강도, 분량 감각만 참고하고", STRUCTURE_TEXT)

    def test_sentence_quality_gate_requires_precision_cohesion_and_compression(self) -> None:
        self.assertIn("## 문장 품질 게이트", SKILL_TEXT)
        self.assertIn("writing-quality.json", SKILL_TEXT)
        self.assertEqual(1, WRITING_QUALITY["schema_version"])
        self.assertEqual(
            {"구체성", "응집성", "압축성"},
            set(WRITING_QUALITY["quality_dimensions"]),
        )
        self.assertEqual(
            ["대상", "방법", "판단 기준", "결과"],
            WRITING_QUALITY["required_evidence_fields"],
        )
        self.assertGreaterEqual(len(WRITING_QUALITY["rules"]), 6)

    def test_worksheet_self_report_stays_a_student_statement(self) -> None:
        self.assertIn("학생이 자기 행동을 적은 내용은 `~했다고 적음`처럼 학생의 진술로 쓰고", SKILL_TEXT)

    def test_d_warning_wording_follows_the_requested_area(self) -> None:
        for text in (SKILL_TEXT, SKELETON_TEXT):
            self.assertIn("완성형 창체 특기사항을", text)
            self.assertIn("완성형 행동특성 및 종합의견을", text)

    def test_output_skeleton_keeps_internal_names_out_of_teacher_responses(self) -> None:
        for name in (
            "teacher_observation",
            "student_product",
            "assessment_result",
            "student_self_report",
            "shared_class_context",
            "curriculum_basis",
            "supporting_lens",
        ):
            self.assertNotIn(name, SKELETON_TEXT)
        self.assertIn("교사 관찰·학생 결과물·평가 결과", SKELETON_TEXT)
        self.assertIn("스크립트 이름·파일 경로·manifest·버전 문자열도 사용자가 요청하지 않으면 쓰지 않는다", SKELETON_TEXT)
        self.assertIn("출처 유형은 교사 관찰, 학생 결과물처럼 일반 언어로 적는다", SKELETON_TEXT)
        self.assertIn("학년도·개정일과, 원문을 대조했는지 요약 기준인지를 일반 언어로 표시", SKILL_TEXT)

    def test_output_skeleton_fixes_the_draft_labels(self) -> None:
        self.assertIn("```markdown\n[세특 초안]\n", SKELETON_TEXT)
        self.assertNotIn("[세특 초안 | 창체 초안", SKELETON_TEXT)
        for label in ("`[창체 초안]`", "`[행특 초안]`", "`[작성 지원]`", "`[학생별 근거 확인 필요]`"):
            self.assertIn(label, SKELETON_TEXT)

    def test_school_level_is_asked_before_drafting(self) -> None:
        self.assertIn("`학교급이 어디인가요? (중학교/고등학교)`라고 한 번 묻고", SKILL_TEXT)
        self.assertIn("엑셀·표 일괄 작업은 처음에 한 번만 묻고 학생별로 묻지 않는다", SKILL_TEXT)
        self.assertIn("점검·분석만 요청했거나", SKILL_TEXT)

    def test_middle_school_draft_uses_the_middle_guideline(self) -> None:
        self.assertNotIn("중학교 기재요령 미확인", SKILL_TEXT)
        self.assertNotIn("중학교 기재요령 미확인", SKELETON_TEXT)
        self.assertIn("guidelines-middle/differences.md", SKILL_TEXT)
        self.assertIn("과목별 세특 500자, 창체 영역별 500자, 행특 300자, 자유학기활동 영역별 1,000자", SKILL_TEXT)
        self.assertIn("특기할 만한 사항이 있는 과목·학생에 입력", SKILL_TEXT)
        self.assertIn("고등학교판에만 있는 규정은 적용하지 않는다", SKILL_TEXT)
        self.assertIn("2026학년도 학교생활기록부 기재요령(중학교)", SKELETON_TEXT)

    def test_guideline_summary_is_the_default_rule_basis(self) -> None:
        # 배포본에는 기재요령 원문 변환본이 없다. 규정 판단은 학교급별 요약이 기준이고, 원문은 등록된 경우에만 문구 확인에 쓴다.
        for path in ("references/guidelines/summary.md", "references/guidelines-middle/summary.md"):
            self.assertIn(path, SKILL_TEXT)
        self.assertNotIn("manifest로 활성 버전을 확인한 뒤", SKILL_TEXT)
        self.assertNotIn("활성 참조본이 없을 때만", SKILL_TEXT)
        self.assertIn("규정을 지어내지 않고 원문 확인과 교육지원청 문의를 안내한다", SKILL_TEXT)
        self.assertIn("요약에 없는 세부는 지어내지 않고 요약이 가리키는 원문 장을 안내한다", SKILL_TEXT)
        self.assertIn("기준: 이 도구가 정리한 요약 기준(교육부 2026학년도 학교생활기록부 기재요령(고등학교), 2026년 2월 12일 개정판 바탕, 원문과 직접 대조하지 않음)", SKELETON_TEXT)
        self.assertNotIn("요약 기준(원문 미대조)", SKELETON_TEXT)
        self.assertIn("원문을 읽지 않았으면 원문을 확인한 것처럼 쓰지 않는다", SKELETON_TEXT)
        self.assertNotIn("공식 확인 여부]", SKELETON_TEXT)

    def test_free_semester_is_routed_and_labelled(self) -> None:
        self.assertIn("[field-free-semester.md](references/field-free-semester.md)", SKILL_TEXT)
        self.assertIn("`[자유학기 초안]`", SKELETON_TEXT)
        self.assertIn("완성형 자유학기활동 특기사항을", SKILL_TEXT)
        self.assertIn("완성형 자유학기활동 특기사항을", SKELETON_TEXT)
        self.assertIn("--field free_semester", SKILL_TEXT)

    def test_review_report_skeleton_has_before_after_and_checkbox(self) -> None:
        self.assertIn("## 검토 보고서 골격(단건·일괄)", SKELETON_TEXT)
        self.assertIn("[생기부 검토 보고서]", SKELETON_TEXT)
        self.assertIn("수정 전 (원문 해당 구간)", SKELETON_TEXT)
        self.assertIn("수정 후 (수정 제안안)", SKELETON_TEXT)
        self.assertIn("| [ ] |", SKELETON_TEXT)
        self.assertIn("| ☐ |", SKELETON_TEXT)
        self.assertIn("필수(기재요령)", SKELETON_TEXT)
        self.assertIn("확인(사실·조건)", SKELETON_TEXT)
        self.assertIn("권장(문체·맞춤법)", SKELETON_TEXT)
        self.assertIn("검토 보고서 골격(단건·일괄)", SKILL_TEXT)


if __name__ == "__main__":
    unittest.main()
