#!/usr/bin/env python3
"""Initialize a local mirror of the Meu Artigo canonical research workspace.

The canonical schema is platform-neutral. Google Drive is the reference cloud
implementation. C.A.D.A. is the operational governance layer; an external work
manager (ClickUp/Jira/Trello) is optional and remains a mirror.
"""
from __future__ import annotations
import argparse, csv, json, os, re, subprocess, sys, tempfile, zipfile
from datetime import date
from pathlib import Path
from method_routes import ROUTES, gate_rows, infer_route, new_profile
from language_config import project_language_settings

FOLDERS = [
    "00_Gestao_e_Continuidade",
    "00_Gestao_e_Continuidade/Snapshots",
    "01_Auditoria_de_Novidade/Notas_de_Auditoria",
    "01_Auditoria_de_Novidade/Artigos_Semente",
    "02_Buscas_e_Exports/Scopus",
    "02_Buscas_e_Exports/Web_of_Science",
    "02_Buscas_e_Exports/Outras_Bases",
    "02_Buscas_e_Exports/Snapshots",
    "03_Screening_e_FullText/FullText_Corpus",
    "03_Screening_e_FullText/Pendentes_de_Acesso",
    "03_Screening_e_FullText/Excluidos_com_Justificativa",
    "04_Evidencias_e_Sintese/Notas_de_Sintese",
    "04_Evidencias_e_Sintese/Figuras_e_Modelos",
    "04_Evidencias_e_Sintese/Claims_Ledger",
    "05_Manuscrito/Rascunhos",
    "05_Manuscrito/Versao_Canonica",
    "06_Submissao/Regras_da_Revista",
    "06_Submissao/Arquivos_Finais",
    "06_Submissao/Anonimizacao",
    "06_Submissao/Comprovantes",
    "99_Arquivo_Historico",
]

TABLES = {
"00_Gestao_e_Continuidade/00_Projeto.csv":["Field","Value","Status","Updated","Notes"],
"00_Gestao_e_Continuidade/01_Protocolo.csv":["Item","Decision","Rationale","Status","Version","Updated"],
"00_Gestao_e_Continuidade/02_Search_Log.csv":["Search_ID","Date","Database_or_source","Conceptual_blocks","Literal_query","Filters","Records_found","Records_exported","Export_file_or_URL","Status","Iteration","Notes"],
"00_Gestao_e_Continuidade/03_Screening.csv":["Record_ID","Source_database","Search_ID","Title","Authors","Year","DOI","Other_identifier","Abstract","Document_type","Language","Pass1_decision","Pass1_reason","Pass2_decision","Pass2_reason","Duplicate_status","Canonical_record_id","Notes","Pass1_AI_proposal","Pass1_AI_reason","Pass1_AI_source","Pass1_reviewed_by","Pass1_review_evidence","Pass1_disagreement_reason","Pass2_AI_proposal","Pass2_AI_reason","Pass2_AI_source","Pass2_reviewed_by","Pass2_review_evidence","Pass2_disagreement_reason"],
"00_Gestao_e_Continuidade/04_FullText_Tracker.csv":["Record_ID","Priority","Full_text_status","Version_accessed","Access_source","Access_date","Full_text_decision","Exclusion_reason","Evidence_matrix_id","File_or_URL","Notes","Access_basis","Rights_basis","License_URI","Rights_evidence","Permission_scope","Attribution_text","Source_sha256","Rights_reviewed_by","Rights_review_evidence"],
"00_Gestao_e_Continuidade/05_Evidence_Matrix.csv":["Evidence_ID","Citation","DOI_or_persistent_ID","Construct_or_concept","Definition_or_claim","Problem_tension_or_risk","Mechanism_relationship_or_finding","Study_design_or_source_type","Sample_data_or_material","Context","Process_or_stage","Actors_or_roles","Decision_right_or_action","Observable_evidence_or_artifact","Boundary_conditions","Limitations","Transferability_to_question","Evidence_role_or_strength","Supporting_locator","Epistemic_label","Notes","Appraisal_family","Appraisal_criteria","Appraisal_judgement","Appraisal_limitations","Appraisal_reviewer","Appraisal_evidence","Appraisal_rationale"],
"00_Gestao_e_Continuidade/06_Journal_Dialogue.csv":["Journal_article","Why_relevant","What_it_already_says","What_new_article_adds","Use_in_manuscript","Citation_status","Notes"],
"00_Gestao_e_Continuidade/07_Normative_Corpus.csv":["ID","Institution","Document","Year","Jurisdiction","Authority_type","Scope","Relevant_constructs","Mechanisms","Lifecycle_stage","Binding_status","URL","Include_status","Version_or_access_date","Notes"],
"00_Gestao_e_Continuidade/08_Synthesis_Log.csv":["Synthesis_ID","Category_or_theme","Evidence_IDs","Cross_source_pattern","Contradictions","Boundary_conditions","Inference","Epistemic_status","Decision","Notes"],
"00_Gestao_e_Continuidade/09_Claims_Ledger.csv":["Claim_ID","Manuscript_section","Claim_text","Claim_type","Evidence_IDs","Counter_Evidence_IDs","Locator_status","Alternative_explanations","Boundary_conditions","Single_source_dependency","Strength","Robustness_status","Robustness_notes","Trace_IDs","Gate_ID","Human_validation","Draft_status","Notes","Inference_warrant","Nearest_prior_Evidence_IDs","Contribution_delta","Novelty_scope","Novelty_search_ref","Researcher_review_evidence"],
"00_Gestao_e_Continuidade/10_Submission_Checklist.csv":["Item","Requirement","Source_of_requirement","Status","Evidence_or_file","Notes"],
"00_Gestao_e_Continuidade/11_CADA_Control.csv":["CADA_ID","Item_type","Title","Description","Scientific_stage","Captured_at","Source_or_trigger","Assigned_to","Execution_mode","Priority","Dependency_IDs","Next_action","Deadline","Deadline_type","Status","Evidence_of_progress","Completion_evidence","Related_artifact","Related_research_IDs","Blocker","Last_updated","External_manager","External_item_ID","Notes"],
"00_Gestao_e_Continuidade/12_PM_Sync.csv":["CADA_ID","Provider","Workspace_or_site","Container_ID","External_item_ID","External_URL","External_status","External_assignee","External_due","Canonical_status","Canonical_assignee","Canonical_deadline","Last_pushed_at","Last_pulled_at","Sync_status","Conflict","Notes"],
"00_Gestao_e_Continuidade/13_Traceability_Log.csv":["Trace_ID","Timestamp","Scientific_stage","CADA_ID","Actor","AI_platform_or_tool","Model_or_version","Action_type","Action_summary","Input_or_source","Source_or_artifact_IDs","Decision_or_output","Rationale","Artifact_before","Artifact_after","Verification_method","Human_validation","Related_Search_IDs","Related_Record_IDs","Related_Evidence_IDs","Related_Claim_IDs","Prompt_or_instruction_summary","Reproducibility_information","Materiality","Status","Notes"],
"00_Gestao_e_Continuidade/14_AI_Use_Log.csv":["AI_Use_ID","Date","Scientific_stage","CADA_ID","Trace_ID","Platform_or_tool","Model_or_version","Purpose","Input_category","Output_category","Materiality","Human_review_method","Human_decision","Accepted_modified_or_rejected","Related_artifacts","Disclosure_required","Disclosure_text_or_note","Notes","Disclosure_category","Human_review_evidence","Confidentiality_review","Model_provider","Execution_environment","Client_surface","Model_configuration","Execution_timestamp","Model_identification_source","Environment_identification_source","Meu_Artigo_version"],
"00_Gestao_e_Continuidade/15_CADA_Dashboard.csv":["Metric","Value","Last_updated","Notes"],
"00_Gestao_e_Continuidade/16_Interoperabilidade.csv":["Export_ID","Timestamp","Standards","Package_path_or_URL","Package_SHA256","Validation_status","Trace_events","Prov_entities","Prov_activities","Prov_agents","RO_Crate_files","Warnings","Notes"],
"00_Gestao_e_Continuidade/17_Decision_Log.csv":["DEC_ID","Timestamp","Scientific_stage","Decision_type","Decision_question","Decision","Alternatives_considered","Rationale","Evidence_IDs","Record_IDs","CADA_ID","Trace_ID","Gate_ID","Status","Decided_by","Impact","Affected_artifacts","Resulting_version","Supersedes_DEC_ID","Notes"],
"00_Gestao_e_Continuidade/18_Human_Validation_Gates.csv":["GATE_ID","Gate_type","Scientific_stage","Name","Entry_condition","Items_to_validate","DEC_IDs","CADA_IDs","Evidence_IDs","Snapshot_before","Decision","Validated_by","Validation_date","Validation_method","Validation_evidence","Trace_ID","Snapshot_after","Status","Blocking_transition","Notes"],
"00_Gestao_e_Continuidade/19_Snapshots.csv":["SNAP_ID","Timestamp","Milestone","Scientific_stage","Trigger","Gate_ID","DEC_IDs","CADA_IDs","Previous_SNAP_ID","Snapshot_path_or_URL","Manifest_path","Manifest_SHA256","Canonical_artifacts","Change_summary","Validation_status","EXPORT_ID","Notes"],
}

def slug(v:str)->str:
    v=re.sub(r"[^a-zA-Z0-9]+","-",v.strip()).strip("-")
    return v or "artigo"

def write_csv(path:Path, headers:list[str]):
    if path.exists(): return
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        csv.writer(f).writerow(headers)


def seed_project_metadata(path: Path, *, name: str, problem: str,
                          article_type: str, method_route: str,
                          journal: str, storage_mode: str,
                          storage_state: str, drive_url: str) -> bool:
    """Persist actual initialization arguments, never inferred science.

    The file is a project metadata register, not a scientific approval.
    Preserve existing researcher-entered rows on every subsequent run.
    """
    if path.is_symlink() or not path.is_file():
        raise ValueError("PROJECT_METADATA_FILE_UNSAFE")
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != TABLES["00_Gestao_e_Continuidade/00_Projeto.csv"]:
            raise ValueError("PROJECT_METADATA_HEADER_INVALID")
        if any(reader):
            return False
    today = date.today().isoformat()
    fields = (
        ("Project_name", name, "USER_INPUT"),
        ("Original_research_problem", problem, "USER_INPUT" if problem.strip() else "PENDING_USER_INPUT"),
        ("Article_type", article_type, "PROVISIONAL_NOT_APPROVED"),
        ("Proposed_method_route", method_route, "PROVISIONAL_NOT_APPROVED"),
        ("Target_journal", journal, "USER_INPUT" if journal.strip() else "PENDING"),
        ("Storage_mode", storage_mode, "TECHNICAL_SETTING"),
        ("Storage_state", storage_state, "NOT_DRIVE_SYNC_PROOF"),
        ("Drive_workspace_url", drive_url, "UNVERIFIED_BY_INITIALIZER" if drive_url else "PENDING"),
    )
    fd, staging = tempfile.mkstemp(prefix=".project-meta-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=TABLES["00_Gestao_e_Continuidade/00_Projeto.csv"])
            writer.writeheader()
            for field, value, status in fields:
                writer.writerow({"Field": field, "Value": value, "Status": status,
                                 "Updated": today, "Notes": "Initialization input; not a research GATE or proof of Drive sync."})
        os.replace(staging, path)
    finally:
        if os.path.exists(staging):
            os.unlink(staging)
    return True

# Project-core validation is intentionally independent of visual workbook generation.
# This helper checks durable local staging only; it never claims Google Drive sync.
CORE_DOCUMENTS = [
    "00_Gestao_e_Continuidade/PROJECT_CONFIG.json",
    "00_Gestao_e_Continuidade/CONTINUIDADE.md",
    "00_Gestao_e_Continuidade/PROTOCOLO.md",
    "00_Gestao_e_Continuidade/RASTREABILIDADE.md",
    "00_Gestao_e_Continuidade/METHOD_PROFILE.json",
    "00_Gestao_e_Continuidade/ANONYMIZATION_PROFILE.json",
    "06_Submissao/Regras_da_Revista/JOURNAL_PROFILE.json",
]


def atomic_write_text(path:Path, value:str):
    """Replace generated metadata atomically, not researcher-controlled documents."""
    fd, name = tempfile.mkstemp(prefix=".init-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(value)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def core_issues(root:Path)->list[str]:
    errors=[]
    for rel in CORE_DOCUMENTS:
        path=root/rel
        if not path.is_file() or path.is_symlink() or not path.stat().st_size:
            errors.append(f"Missing, empty or unsafe essential file: {rel}")
            continue
        if path.suffix == ".json":
            try:
                parsed=json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(parsed, dict):
                    errors.append(f"Essential JSON is not an object: {rel}")
            except (ValueError, UnicodeError, OSError):
                errors.append(f"Unreadable essential JSON: {rel}")
    for rel,headers in TABLES.items():
        path=root/rel
        if not path.is_file() or path.is_symlink():
            errors.append(f"Missing or unsafe essential table: {rel}")
            continue
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                actual=next(csv.reader(f),[])
            if actual != headers:
                errors.append(f"Invalid table header: {rel}")
        except (OSError, UnicodeError, csv.Error):
            errors.append(f"Unreadable essential table: {rel}")
    cada=root/"00_Gestao_e_Continuidade/11_CADA_Control.csv"
    if cada.is_file():
        try:
            with cada.open("r", encoding="utf-8-sig", newline="") as f:
                ids={r["CADA_ID"] for r in csv.DictReader(f)}
            if not {"CADA-0001","CADA-0002","CADA-0003"}.issubset(ids):
                errors.append("Initial C.A.D.A. task register incomplete")
        except (OSError, UnicodeError, KeyError, csv.Error):
            errors.append("Initial C.A.D.A. task register unreadable")
    gates=root/"00_Gestao_e_Continuidade/18_Human_Validation_Gates.csv"
    if gates.is_file():
        try:
            with gates.open("r", encoding="utf-8-sig", newline="") as f:
                rows=list(csv.DictReader(f))
            if len(rows) != 7 or len({r["GATE_ID"] for r in rows}) != 7:
                errors.append("Initial seven-gate register incomplete")
        except (OSError, UnicodeError, KeyError, csv.Error):
            errors.append("Initial seven-gate register unreadable")
    return errors


def mark_core_ready(root:Path):
    """Mark the seed operational milestone done only after core verification."""
    cada=root/"00_Gestao_e_Continuidade/11_CADA_Control.csv"
    with cada.open("r", encoding="utf-8-sig", newline="") as f:
        reader=csv.DictReader(f)
        headers=list(reader.fieldnames or [])
        rows=list(reader)
    if rows and rows[0].get("CADA_ID") == "CADA-0001" and rows[0].get("Status") == "CAPTURED" and rows[0].get("Source_or_trigger") == "project initialization":
        rows[0]["Status"]="DONE"
        rows[0]["Evidence_of_progress"]="Verified initial local core files and table headers."
        rows[0]["Completion_evidence"]="Local core verified: CONTINUIDADE.md, PROTOCOLO.md, configurations and CSV tables (XLSX and Drive sync not asserted)."
        fd,name=tempfile.mkstemp(prefix=".cada-seed-", suffix=".tmp", dir=cada.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8-sig", newline="") as f:
                writer=csv.DictWriter(f, fieldnames=headers)
                writer.writeheader()
                writer.writerows(rows)
            os.replace(name,cada)
        finally:
            if os.path.exists(name):
                os.unlink(name)


def valid_visual_workbook(path:Path)->bool:
    """Reject incomplete, empty, or corrupt XLSX files; never silently overwrite."""
    if not path.is_file() or path.is_symlink():
        return False
    try:
        if path.stat().st_size > 100_000_000:
            return False
        with zipfile.ZipFile(path) as z:
            members=z.infolist()
            if len(members)>5000 or sum(i.file_size for i in members)>256_000_000:
                return False
            names={i.filename for i in members}
            return ("[Content_Types].xml" in names and "xl/workbook.xml" in names
                    and z.testzip() is None)
    except (OSError, zipfile.BadZipFile, zipfile.LargeZipFile):
        return False


def build_optional_visual_matrix(root:Path, a, *, target_journal:str, journal_mode:str, journal_profile_status:str, pm:str)->str:
    matrix=root/f"00_Gestao_e_Continuidade/MATRIZ_MESTRA_{slug(a.name)}.xlsx"
    if matrix.exists() or matrix.is_symlink():
        return "EXISTS_VERIFIED" if valid_visual_workbook(matrix) else "INVALID_EXISTING_XLSX_REQUIRES_REVIEW"
    builder=Path(__file__).with_name("build_matrix_template.py")
    if not builder.is_file():
        return "PENDING_BUILDER_MISSING"
    fd,name=tempfile.mkstemp(prefix=".matrix-", suffix=".xlsx", dir=matrix.parent)
    os.close(fd)
    temporary=Path(name)
    try:
        command=[
            sys.executable,str(builder),
            "--output",str(temporary),
            "--project-name",a.name,
            "--problem",a.problem,
            "--article-type",a.article_type,
            "--target-journal",target_journal,
            "--journal-mode",journal_mode,
            "--journal-profile-status",journal_profile_status,
            "--pm-provider",(pm or "NONE"),
        ]
        try:
            subprocess.run(command, check=True, capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            return "PENDING_TIMEOUT"
        except subprocess.CalledProcessError as exc:
            if "XLSX_UNAVAILABLE" in (exc.stderr or ""):
                return "PENDING_XLSX_DEPENDENCY_UNAVAILABLE"
            return "PENDING_GENERATOR_FAILED"
        except OSError:
            return "PENDING_RUNTIME_ERROR"
        if not valid_visual_workbook(temporary):
            return "PENDING_INVALID_GENERATED_XLSX"
        if matrix.exists() or matrix.is_symlink():
            return "EXISTS_VERIFIED" if valid_visual_workbook(matrix) else "INVALID_EXISTING_XLSX_REQUIRES_REVIEW"
        os.replace(temporary,matrix)
        return "CREATED_VERIFIED"
    finally:
        temporary.unlink(missing_ok=True)


def seed_cada(path:Path, project_name:str, pm_provider:str):
    with path.open("r",encoding="utf-8-sig",newline="") as f:
        existing=list(csv.DictReader(f))
    if existing:
        return
    today=date.today().isoformat()
    rows=[
        {
            "CADA_ID":"CADA-0001","Item_type":"MILESTONE","Title":'Initialize research workspace',
            "Description":"Create the canonical artifacts and C.A.D.A. operational management layer.","Scientific_stage":"00",
            "Captured_at":today,"Source_or_trigger":"project initialization","Assigned_to":"AGENT",
            "Execution_mode":"AUTONOMOUS","Priority":"HIGH","Dependency_IDs":"",
            "Next_action":"Verify canonical artifacts and begin the novelty audit.","Deadline":"",
            "Deadline_type":"TO_DEFINE","Status":"CAPTURED","Evidence_of_progress":"Local core preparation started.",
            "Completion_evidence":"",
            "Related_artifact":"00_Gestao_e_Continuidade/","Related_research_IDs":"","Blocker":"",
            "Last_updated":today,"External_manager":pm_provider or "NONE","External_item_ID":"",
            "Notes":f"Project: {project_name}",
        },
        {
            "CADA_ID":"CADA-0002","Item_type":"TASK","Title":"Carry out the initial novelty and terminology audit",
            "Description":"Locate nearby literature and examine the proposed contribution before larger searches.",
            "Scientific_stage":"01","Captured_at":today,"Source_or_trigger":"project initialization",
            "Assigned_to":"AGENT","Execution_mode":"AUTONOMOUS_WITH_USER_DECISIONS","Priority":"HIGH",
            "Dependency_IDs":"CADA-0001","Next_action":"Conduct the initial novelty search and record nearby studies.",
            "Deadline":"","Deadline_type":"TO_DEFINE","Status":"READY","Evidence_of_progress":"",
            "Completion_evidence":"",
            "Related_artifact":"01_Auditoria_de_Novidade/","Related_research_IDs":"","Blocker":"",
            "Last_updated":today,"External_manager":pm_provider or "NONE","External_item_ID":"",
            "Notes":"",
        },
        {
            "CADA_ID":"CADA-0003","Item_type":"TASK","Title":'Define and freeze methodological design and protocol v1',
            "Description":'Classify article/review type and freeze criteria and strategy before searching at scale.',
            "Scientific_stage":"02-03","Captured_at":today,"Source_or_trigger":"project initialization",
            "Assigned_to":"AGENT+RESEARCHER","Execution_mode":"DECISION_REQUIRED","Priority":"HIGH",
            "Dependency_IDs":"CADA-0002","Next_action":'Wait for new audit; then propose design and protocol v1.',
            "Deadline":"","Deadline_type":"DEPENDENCY","Status":"CAPTURED","Evidence_of_progress":"",
            "Completion_evidence":"",
            "Related_artifact":"00_Gestao_e_Continuidade/PROTOCOLO.md","Related_research_IDs":"",
            "Blocker":"CADA-0002","Last_updated":today,"External_manager":pm_provider or "NONE",
            "External_item_ID":"","Notes":"",
        }
    ]
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=TABLES["00_Gestao_e_Continuidade/11_CADA_Control.csv"])
        w.writeheader(); w.writerows(rows)


def seed_gates(path:Path, route:str="UNDECIDED"):
    with path.open("r",encoding="utf-8-sig",newline="") as f:
        existing=list(csv.DictReader(f))
    if existing:
        return
    rows=[
        ["GATE-0001","QUESTION_CONTRIBUTION","01","Question and contribution","Initial novelty audit completed.","Proposed question, objective, contribution and limits.","","CADA-0002","","","PENDING","","","","","","","PENDING",'Definition of the methodological design',""],
        ["GATE-0002","METHOD_PROTOCOL","02-03",'Method and protocol','Methodological design and protocol v1 prepared.','Method, criteria, scope, roles of the bases and screening rules.',"","CADA-0003","","","PENDING","","","","","","","PENDING","Larger-scale search",""],
        ["GATE-0003","SEARCH_STRATEGY","03-04","Search strategy","Search queries and filters prepared and checked.","Conceptual blocks, literal queries, filters and databases.","","","","","PENDING","","","","","","","PENDING","Execution of canonical searches",""],
        ["GATE-0004","CORPUS_FREEZE","08-09","Corpus freeze","Screening and full-text eligibility reconciled with actual counts.","Eligible corpus, exclusions, duplicates and final counts.","","","","","PENDING","","","","","","","PENDING","Final extraction and synthesis of the corpus",""],
        ["GATE-0005","SYNTHESIS","10","Synthesis and theoretical contribution","Cross-source synthesis stabilized.","Categories, contradictions, inferences and propositions/models.","","","","","PENDING","","","","","","","PENDING","Substantive manuscript drafting",""],
        ["GATE-0006","CLAIMS_AUDIT","12-13","Claims and scientific audit",'Main claims linked to evidence; contrary evidence, alternative explanations, source dependence and audited limits.','Claims, Evidence_IDs, Counter_Evidence_IDs, locators, alternative explanations, boundary conditions, source dependency, robustness, use of AI, and applicable editorial adherence.',"","","","","PENDING","","","","","","","PENDING","Final version release",""],
        ["GATE-0007","SUBMISSION_RELEASE","14","Submission readiness approval",'Canonical version, checklist, magazine profile, anonymization and transparency reconciled.',"Final manuscript, JOURNAL_PROFILE, checked official guidelines, anonymization profile, ANONYMIZATION_AUDIT report, hidden metadata, disclosures and exact submission files.","","","","","PENDING","","","","","","","PENDING","External submission",""],
    ]
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f)
        w.writerow(TABLES["00_Gestao_e_Continuidade/18_Human_Validation_Gates.csv"])
        w.writerows(gate_rows(route, rows))

def main(argv=None)->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--path",default=".")
    ap.add_argument("--name",required=True)
    ap.add_argument("--problem",default="")
    ap.add_argument("--article-type",default="undecided")
    ap.add_argument("--method-route",choices=ROUTES,default="",help="Specific research route. Ambiguous article types stay UNDECIDED; confirmation remains human.")
    ap.add_argument("--interaction-language",default="auto",help="AUTO follows the researcher's conversation; fixed tags like pt-BR require explicit selection")
    ap.add_argument("--interaction-language-confirmed",action="store_true",help="Confirms the researcher explicitly selected this fixed conversation language")
    ap.add_argument("--manuscript-language",default="undecided",help="Journal/researcher manuscript language independent from conversation, e.g. en or pt-BR")
    ap.add_argument("--target-journal",default="")
    ap.add_argument("--journal-guidelines-source",default="",help="Official author-guidelines URL/file when already known")
    ap.add_argument("--journal-template-source",default="",help="Official journal template/layout URL/file when already known")
    ap.add_argument("--pm-provider",default="",help="Optional primary work manager: clickup, jira, trello, or equivalent")
    ap.add_argument("--storage-mode",choices=["GOOGLE_DRIVE_STAGING","WORK_FALLBACK"],default="GOOGLE_DRIVE_STAGING",
                    help="GOOGLE_DRIVE_STAGING is temporary local staging for a Drive-canonical project. WORK_FALLBACK requires explicit user authorization.")
    ap.add_argument("--drive-workspace-url",default="",help="Verified canonical Google Drive project root when already created")
    ap.add_argument("--fallback-authorized-by",default="",help="Required for WORK_FALLBACK; exact actor/user who explicitly authorized continuing without Drive")
    ap.add_argument("--fallback-authorized-at",default="",help="ISO date/time of explicit fallback authorization")
    ap.add_argument("--legacy-csv-staging",action="store_true",help="Compatibility only: private temporary CSV staging; never publish as canonical matrix")
    ap.add_argument("--skip-visual",action="store_true",help=argparse.SUPPRESS)
    a=ap.parse_args(argv)
    method_route=a.method_route or infer_route(a.article_type)
    locale_settings=project_language_settings(a.interaction_language,a.manuscript_language,
        explicitly_selected=a.interaction_language_confirmed)

    pm=(a.pm_provider or "").strip().lower()
    storage_mode=(a.storage_mode or "").strip().upper()
    drive_workspace_url=(a.drive_workspace_url or "").strip()
    fallback_by=(a.fallback_authorized_by or "").strip()
    fallback_at=(a.fallback_authorized_at or "").strip()
    if storage_mode=="WORK_FALLBACK" and not fallback_by:
        ap.error("--storage-mode WORK_FALLBACK requires --fallback-authorized-by after explicit user confirmation")
    if not a.legacy_csv_staging:
        from matrix_workspace import finalize_seed, verify, engine
        parent=Path(a.path).resolve()
        parent.mkdir(parents=True,exist_ok=True)
        target=parent/f"ARTIGO_{slug(a.name)}_{date.today().year}"
        try:
            if target.exists() or target.is_symlink():
                result=verify(target)
            else:
                engine()  # Absent XLSX engine is a blocker, not a CSV fallback.
                import contextlib, io
                with tempfile.TemporaryDirectory(prefix=".matrix-init-",dir=parent) as t:
                    args=list(sys.argv[1:] if argv is None else argv)
                    args += ["--path",t,"--legacy-csv-staging","--skip-visual"]
                    with contextlib.redirect_stdout(io.StringIO()):
                        rc=main(args)
                    if rc: return rc
                    staged=Path(t)/target.name
                    result=finalize_seed(staged,a.name)
                    if target.exists() or target.is_symlink(): raise ValueError("PROJECT_ALREADY_EXISTS")
                    os.rename(staged,target)
                    result=verify(target)
            print(target)
            print("matrix_status=CREATED_VERIFIED")
            print("init_result_json="+json.dumps({**result,"project_root":str(target),"local_core_status":"VERIFIED","visual_matrix_status":"CREATED_VERIFIED","human_scientific_gates_approved_by_initializer":False},sort_keys=True))
            return 0
        except (ValueError,OSError,KeyError,zipfile.BadZipFile) as exc:
            print("MASTER_MATRIX_BLOCKED: "+str(exc),file=sys.stderr); return 2
    storage_state=("DRIVE_WORKSPACE_READY" if (storage_mode=="GOOGLE_DRIVE_STAGING" and drive_workspace_url)
                   else "DRIVE_STAGING_PENDING_UPLOAD" if storage_mode=="GOOGLE_DRIVE_STAGING"
                   else "WORK_FALLBACK_AUTHORIZED")
    fallback_authorized=(storage_mode=="WORK_FALLBACK" and bool(fallback_by))
    if fallback_authorized and not fallback_at:
        fallback_at=date.today().isoformat()
    target_journal=(a.target_journal or "").strip()
    journal_guidelines=(a.journal_guidelines_source or "").strip()
    journal_template=(a.journal_template_source or "").strip()
    journal_mode="JOURNAL_NEUTRAL" if not target_journal else "JOURNAL_AWARE_PENDING_PROFILE"
    journal_profile_status="TO_DEFINE" if not target_journal else ("LOADED" if (journal_guidelines or journal_template) else "PENDING_RULES")
    root=Path(a.path).resolve()/f"ARTIGO_{slug(a.name)}_{date.today().year}"
    root.mkdir(parents=True,exist_ok=True)
    for f in FOLDERS:(root/f).mkdir(parents=True,exist_ok=True)

    cfg=root/"00_Gestao_e_Continuidade/PROJECT_CONFIG.json"
    if not cfg.exists():
        cfg.write_text(json.dumps({
            "project_name":a.name,
            "research_input":a.problem,
            "article_type":a.article_type,
            "method_route":method_route,
            "method_route_governance_required":True,
            "method_route_version":1,
            **locale_settings,
            "created":date.today().isoformat(),
            "status":"INITIALIZING",
            "cada_governance":True,
            "cada_science_boundary_required":True,
            "cada_role":"OPERATIONAL_MANAGEMENT_NOT_SCIENTIFIC_METHOD",
            "storage_policy":"GOOGLE_DRIVE_FIRST",
            "storage_mode":storage_mode,
            "storage_state":storage_state,
            "canonical_storage_backend":"GOOGLE_DRIVE" if storage_mode=="GOOGLE_DRIVE_STAGING" else "WORK_FALLBACK",
            "google_drive_workspace_url":drive_workspace_url or None,
            "fallback_authorized":fallback_authorized,
            "fallback_authorized_by":fallback_by or None,
            "fallback_authorized_at":fallback_at or None,
            "work_management_mode":"MATRIX_PLUS_EXTERNAL" if pm else "MATRIX_ONLY",
            "work_management_provider":pm or None,
            "work_management_role":"OPTIONAL_OPERATIONAL_MIRROR",
            "traceability_enabled":True,
            "interoperable_provenance_enabled":True,
            "provenance_standards":["W3C PROV-O","RO-Crate 1.3","SHA-256"],
            "scientific_decision_log_enabled":True,
            "human_validation_gates_enabled":True,
            "formative_gates_required":True,
            "screening_human_decisions_required":True,
            "scientific_snapshots_enabled":True,
            "corpus_map_enabled":True,
            "grounded_corpus_mode_enabled":True,
            "target_journal":target_journal or None,
            "journal_construction_mode":journal_mode,
            "journal_profile_status":journal_profile_status,
            "journal_aware_construction_enabled":True,
            "claim_robustness_audit_enabled":True,
            "critical_appraisal_required":True,
            "claim_integrity_required":True,
            "source_verification_required":True,
            "trace_receipts_required":True,
            "fulltext_rights_audit_required":True,
            "presentation_mode":"MINIMAL",
            "editorial_ai_disclosure_required":True,
            "anonymization_policy_enabled":True,
            "default_external_artifact_mode":"EXTERNAL_ANONYMIZED",
            "anonymization_profile_status":"TO_CONFIGURE",
            "metadata_policy":"ZERO_NONESSENTIAL_METADATA",
        },ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    anonymization_profile=root/"00_Gestao_e_Continuidade/ANONYMIZATION_PROFILE.json"
    if not anonymization_profile.exists():
        anonymization_profile.write_text(json.dumps({
            "schema_version":"1.1",
            "status":"TO_CONFIGURE",
            "metadata_policy":"ZERO_NONESSENTIAL_METADATA",
            "default_external_artifact_mode":"EXTERNAL_ANONYMIZED",
            "blind_review_mode":"AUTO",
            "sensitive_terms":{
                "author_names":[],
                "name_variants":[],
                "emails":[],
                "orcids":[],
                "affiliations":[],
                "departments_units":[],
                "institutional_identifiers":[],
                "case_site_names":[],
                "participant_identifiers":[],
                "account_usernames":[],
                "local_path_tokens":[],
                "custom_terms":[]
            },
            "rules":{
                "strip_document_metadata":True,
                "strip_all_nonessential_metadata":True,
                "forbid_generator_metadata":True,
                "normalize_package_timestamps":True,
                "remove_comments_and_revision_authors":True,
                "inspect_hidden_content":True,
                "inspect_filenames_and_paths":True,
                "inspect_visual_outputs":True,
                "separate_identified_title_page":True
            },
            "verified_by":"",
            "verified_at":"",
            "notes":"CONFIDENTIAL CONTROL FILE. Never include in external/shareable packages."
        },ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    journal_profile=root/"06_Submissao/Regras_da_Revista/JOURNAL_PROFILE.json"
    if not journal_profile.exists():
        journal_profile.write_text(json.dumps({
            "schema_version":"1.0",
            "status":journal_profile_status,
            "construction_mode":journal_mode,
            "journal_name":target_journal,
            "journal_url":"",
            "guidelines_source":journal_guidelines,
            "template_source":journal_template,
            "rules_verified_at":"",
            "official_rules_verified":False,
            "article_type":"",
            "formal_contract":{
                "word_or_page_limit":"",
                "section_requirements":[],
                "abstract_rules":"",
                "keyword_rules":"",
                "reference_style":"",
                "tables_figures_rules":"",
                "anonymization_rules":"",
                "title_page_rules":"",
                "cover_letter":"",
                "highlights":"",
                "graphical_abstract":"",
                "supplementary_material":"",
                "ai_policy":"",
                "data_policy":"",
                "orcid":"",
                "credit_taxonomy":"",
                "conflicts_of_interest":"",
                "funding_statement":"",
                "ethics_statement":"",
                "fees":"",
                "file_formats":"",
                "other_requirements":[]
            },
            "ai_disclosure_policy":{
                "status":"PENDING","source":"","verified_at":"",
                "statement_location":"","category_rules":{}
            },
            "ai_disclosure_attestation":{
                "status":"PENDING","reviewed_by":"","reviewed_at":"",
                "evidence_ref":"","ai_log_sha256":""
            },
            "scientific_profile":{
                "aims_scope":"",
                "contribution_profile":"",
                "common_article_genres":"",
                "journal_dialogue_notes":"",
                "recent_relevant_articles":[]
            },
            "planning":{
                "provisional_section_budget":{},
                "required_submission_artifacts":[]
            },
            "source_files_or_urls":[x for x in [journal_guidelines,journal_template] if x],
            "notes":""
        },ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    for rel,h in TABLES.items():write_csv(root/rel,h)

    seed_project_metadata(
        root / "00_Gestao_e_Continuidade/00_Projeto.csv",
        name=a.name, problem=a.problem, article_type=a.article_type,
        method_route=method_route, journal=target_journal, storage_mode=storage_mode,
        storage_state=storage_state, drive_url=drive_workspace_url,
    )

    submission_path=root/"00_Gestao_e_Continuidade/10_Submission_Checklist.csv"
    with submission_path.open("r",encoding="utf-8-sig",newline="") as f:
        submission_existing=list(csv.DictReader(f))
    if not submission_existing:
        submission_rows=[
            ["Anonymization: visible content",'Authors, affiliations, contacts, acknowledgments and other identifiers compatible with the review modality.','Meu Artigo policy + official journal rules',"PENDING","",""],
            ["Anonymization: hidden metadata",'ZERO_NONESSENTIAL_METADATA Policy: remove Author/Creator/Producer/Generator/Application, creation/modification, OOXML properties, XMP/EXIF/IPTC, comments, reviews, notes, package timestamps and other non-essential sources; no labels like Python/pypdf/ReportLab/Matplotlib/LibreOffice can remain.','Meu Artigo policy + official journal rules',"PENDING","",""],
            ["Anonymization: names, paths and links",'File name, local paths, private links, and account identifiers must not unduly reveal authorship.','Meu Artigo policy',"PENDING","",""],
            ["Anonymization: participants/cases","Participant, organization and location identifiers must comply with confidentiality and the applicable research protocol.",'Meu Artigo policy + study protocol',"PENDING","",""],
            ["Anonymization: final audit","Exact output files must have ANONYMIZATION_AUDIT PASS or PASS_WITH_HUMAN_REVIEW before external release.",'Meu Artigo policy',"PENDING","",""],
        ]
        with submission_path.open("w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f); w.writerow(TABLES["00_Gestao_e_Continuidade/10_Submission_Checklist.csv"]); w.writerows(submission_rows)

    seed_cada(root/"00_Gestao_e_Continuidade/11_CADA_Control.csv",a.name,pm)
    method_profile=root/"00_Gestao_e_Continuidade/METHOD_PROFILE.json"
    if not method_profile.exists():
        method_profile.write_text(json.dumps(new_profile(method_route, a.article_type),
            ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    seed_gates(root/"00_Gestao_e_Continuidade/18_Human_Validation_Gates.csv",method_route)

    trace=root/"00_Gestao_e_Continuidade/13_Traceability_Log.csv"
    with trace.open("r",encoding="utf-8-sig",newline="") as f:
        trace_rows=list(csv.DictReader(f))
    if not trace_rows:
        with trace.open("w",newline="",encoding="utf-8-sig") as f:
            w=csv.DictWriter(f,fieldnames=TABLES["00_Gestao_e_Continuidade/13_Traceability_Log.csv"])
            w.writeheader()
            w.writerow({
                "Trace_ID":"TRACE-0001","Timestamp":date.today().isoformat(),"Scientific_stage":"00",
                "CADA_ID":"CADA-0001","Actor":"SCRIPT","AI_platform_or_tool":"init_project.py",
                "Model_or_version":"","Action_type":"WORKSPACE_INITIALIZATION",
                "Action_summary":"Initialized project workspace scaffold after storage mode was explicitly resolved.",
                "Input_or_source":"User project name/problem","Source_or_artifact_IDs":"",
                "Decision_or_output":f"Workspace scaffold created with storage_mode={storage_mode}, storage_state={storage_state}.","Rationale":"Google Drive is canonical by default; Work/local fallback is permitted only after explicit authorization.",
                "Artifact_before":"","Artifact_after":"00_Gestao_e_Continuidade/",
                "Verification_method":"File/table creation","Human_validation":"PENDING",
                "Related_Search_IDs":"","Related_Record_IDs":"","Related_Evidence_IDs":"","Related_Claim_IDs":"",
                "Prompt_or_instruction_summary":"Initialize article research project.","Reproducibility_information":"Run init_project.py with project arguments.",
                "Materiality":"ADMINISTRATIVE","Status":"UNVERIFIED","Notes":"Initialization scaffold recorded without independent execution receipt."
            })

    dash=root/"00_Gestao_e_Continuidade/15_CADA_Dashboard.csv"
    with dash.open("r",encoding="utf-8-sig",newline="") as f:
        dash_rows=list(csv.DictReader(f))
    if not dash_rows:
        today=date.today().isoformat()
        metrics=[
            ("Management_mode","MATRIX_PLUS_EXTERNAL" if pm else "MATRIX_ONLY","Spreadsheet is always canonical."),
            ("Current_scientific_stage","01 — Novelty audit",""),
            ("Current_stage_outcome","Nearest literature assessed and contribution/question refined.",""),
            ("Total_active_items","2",""),
            ("Ready_items","1",""),
            ("In_progress_items","0",""),
            ("Waiting_items","0",""),
            ("Blocked_items","0",""),
            ("Next_CADA_ID","CADA-0002",""),
            ("Next_action","Run first novelty/terminology scan.",""),
            ("Next_owner","AGENT",""),
            ("Next_due","TO_DEFINE",""),
            ("Traceability_gaps","0","Initial trace event created."),
            ("Substantive_AI_uses_unreviewed","0",""),
            ("External_PM_provider",pm or "NONE",""),
            ("External_PM_sync_health","NOT_APPLICABLE" if not pm else "NOT_INITIALIZED",""),
            ("Material_decisions","0",""),
            ("Next_human_gate","GATE-0001","Question & contribution"),
            ("Snapshots","0",""),
        ]
        with dash.open("w",newline="",encoding="utf-8-sig") as f:
            w=csv.DictWriter(f,fieldnames=TABLES["00_Gestao_e_Continuidade/15_CADA_Dashboard.csv"])
            w.writeheader()
            for metric,value,notes in metrics:
                w.writerow({"Metric":metric,"Value":value,"Last_updated":today,"Notes":notes})

    rast=root/"00_Gestao_e_Continuidade/RASTREABILIDADE.md"
    if not rast.exists():
        rast.write_text(f"""# RASTREABILIDADE — {a.name}

Updated: {date.today().isoformat()}

## Purpose

This file explains how the article is being constructed. It complements CONTINUIDADE.md, which explains the current state and next action.

## Project origin
- Original research input: {a.problem or '[USER INPUT REQUIRED]'}
- Article/review design: {a.article_type}

## Storage mode
- Policy: GOOGLE_DRIVE_FIRST
- Mode: {storage_mode}
- State: {storage_state}
- Drive workspace: {drive_workspace_url or 'PENDING / NOT AVAILABLE'}
- Work/local fallback authorized: {'YES' if fallback_authorized else 'NO'}
- Fallback authorized by: {fallback_by or 'N/A'}
- Fallback authorized at: {fallback_at or 'N/A'}

## Management mode
- C.A.D.A.: enabled
- Spreadsheet/matrix: canonical
- External work manager: {pm or 'none'}
- Mode: {'MATRIX_PLUS_EXTERNAL' if pm else 'MATRIX_ONLY'}

## Process provenance
- TRACE-0001 — canonical workspace initialized before substantive research.

## AI use
- No substantive AI-use event has yet been recorded in 14_AI_Use_Log.

## Journal-aware construction
- Target journal: {target_journal or 'TO_DEFINE'}
- Construction mode: {journal_mode}
- Journal profile status: {journal_profile_status}
- Rules/template source: {journal_guidelines or journal_template or 'not supplied'}

## Method and search provenance
- Not started.

## Corpus and evidence provenance
- Not started.

## Synthesis and manuscript provenance
- Not started.

## Human validation checkpoints
- Initial workspace creation: pending researcher review.

## Provenance gaps
- None known at initialization.
""",encoding="utf-8")

    cont=root/"00_Gestao_e_Continuidade/CONTINUIDADE.md"
    if not cont.exists():
        cont.write_text(f"""# CONTINUIDADE — {a.name}
Updated: {date.today().isoformat()}

## 1. User research input
{a.problem or '[USER INPUT REQUIRED]'}

## 2. Current research object
- Scientific route: {method_route} — pending actual researcher confirmation
- Route configuration: 00_Gestao_e_Continuidade/METHOD_PROFILE.json
- Current question: [TO REFINE]
- Objective: [TO REFINE]
- Intended contribution: [TO REFINE]
- Article/review design: {a.article_type}
- Scope and exclusions: [TO DEFINE]

## 3. Tool and integration status
- Method route: {method_route} — planning only, not scientific validation
- Storage policy: GOOGLE_DRIVE_FIRST
- Storage mode: {storage_mode}
- Storage state: {storage_state}
- Google Drive workspace: {drive_workspace_url or 'PENDING / NOT AVAILABLE'}
- Work/local fallback authorized: {'YES' if fallback_authorized else 'NO'}
- Fallback authorized by: {fallback_by or 'N/A'}
- Fallback authorized at: {fallback_at or 'N/A'}
- Persistent workspace: {'GOOGLE DRIVE CANONICAL / LOCAL STAGING' if storage_mode=='GOOGLE_DRIVE_STAGING' else 'WORK/LOCAL FALLBACK — EXPLICITLY AUTHORIZED'}
- Academic discovery: UNKNOWN
- Citation context: UNKNOWN
- Academic web/publisher retrieval: UNKNOWN
- Scopus access: UNKNOWN
- Web of Science access: UNKNOWN
- Work-management mode: {'MATRIX_PLUS_EXTERNAL' if pm else 'MATRIX_ONLY'}
- Spreadsheet/matrix management: ACTIVE
- Work-management provider: {pm or 'NONE / OPTIONAL'}
- Traceability: ACTIVE
- Interoperable provenance: ACTIVE — W3C PROV-O / RO-Crate 1.3 / SHA-256
- Scientific decision log: ACTIVE
- Human validation gates: ACTIVE
- Scientific snapshots: ACTIVE
- Corpus Map: AVAILABLE AFTER RETAINED CORPUS
- Grounded Corpus Mode: AVAILABLE AFTER VALIDATED FULL TEXT
- Journal-aware construction: {journal_mode}
- Journal profile: {journal_profile_status}
- Claim robustness audit: ACTIVE AT GATE-0006

## 4. Canonical workspace links
- Project root: {drive_workspace_url or ('WORK/LOCAL FALLBACK' if fallback_authorized else 'DRIVE UPLOAD/SYNC PENDING')}
- Master matrix: 00_Gestao_e_Continuidade/MATRIZ_MESTRA_{slug(a.name)}.xlsx when generator is available; CSV mirrors remain canonical-compatible
- Protocol: 00_Gestao_e_Continuidade/PROTOCOLO.md
- C.A.D.A. control: 00_Gestao_e_Continuidade/11_CADA_Control.csv
- PM sync: 00_Gestao_e_Continuidade/12_PM_Sync.csv
- Traceability log: 00_Gestao_e_Continuidade/13_Traceability_Log.csv
- AI use log: 00_Gestao_e_Continuidade/14_AI_Use_Log.csv
- C.A.D.A. dashboard: 00_Gestao_e_Continuidade/15_CADA_Dashboard.csv
- Traceability summary: 00_Gestao_e_Continuidade/RASTREABILIDADE.md
- Interoperability export log: 00_Gestao_e_Continuidade/16_Interoperabilidade.csv
- Scientific decisions: 00_Gestao_e_Continuidade/17_Decision_Log.csv
- Human validation gates: 00_Gestao_e_Continuidade/18_Human_Validation_Gates.csv
- Scientific snapshots: 00_Gestao_e_Continuidade/19_Snapshots.csv
- Snapshot directory: 00_Gestao_e_Continuidade/Snapshots/
- Corpus Map: 04_Evidencias_e_Sintese/MAPA_CORPUS.md (generated only when real retained corpus exists)
- Corpus Map data: 04_Evidencias_e_Sintese/MAPA_CORPUS.json
- Journal profile: 06_Submissao/Regras_da_Revista/JOURNAL_PROFILE.json
- Manuscript: not started

## 5. Frozen decisions
- Storage policy is GOOGLE_DRIVE_FIRST.
- Work/local storage may be canonical only after explicit fallback authorization.
- C.A.D.A. operational governance enabled.
- Spreadsheet/matrix management is the universal default.
- External work manager is an optional operational mirror, never the scientific source of truth.
- Scientific-process traceability is enabled from project initialization.
- W3C PROV / RO-Crate export is available for audit snapshots and submission packages.
- Material scientific decisions receive DEC_ID values.
- Seven default human validation gates govern critical scientific transitions without interrupting routine autonomy.
- Frozen project states receive SNAP_ID values and SHA-256 manifests.
- Corpus mapping remains data-driven and exploratory unless the research design explicitly adopts bibliometrics.
- Grounded Corpus Mode is restricted to validated full text and never silently supplements from model memory.
- If a target journal is known, its official rules/template must shape manuscript presentation from the beginning.
- Journal rules may shape presentation and architecture, never scientific findings or evidence.
- Material claims must undergo robustness/contestability review before GATE-0006 is approved.

## 6. Search status
- Not started.

## 7. Deduplication and screening status
- Not started.

## 8. Full-text status
- Not started.

## 9. Evidence-matrix status
- Not started.

## 10. Synthesis status
- Not started.

## 11. Manuscript status
- Not started.

## 12. Journal/submission status
- Target journal: {target_journal or 'TO_DEFINE'}
- Construction mode: {journal_mode}
- Journal profile status: {journal_profile_status}
- Guidelines/template source: {journal_guidelines or journal_template or 'not supplied'}
- Submission checklist: not started.

## 13. Open issues and blockers
- Refine research object and run novelty audit.

## 14. Next valid action
- CADA_ID: CADA-0002
- Action: Run first novelty/terminology scan.
- Owner: AGENT
- Due: TO_DEFINE

## 15. Change log
- {date.today().isoformat()} — workspace initialized with C.A.D.A. governance.

## 16. C.A.D.A. dashboard

### Current stage
- Stage: 01 — Novelty audit
- Stage outcome required: nearest literature assessed and contribution/question refined.

### Active work
- READY: CADA-0002
- IN_PROGRESS: none
- WAITING/BLOCKED: CADA-0003 waits for CADA-0002

### Deadlines
- Hard/external: none known
- Internal targets: TO_DEFINE

### Next valid action
- CADA_ID: CADA-0002
- Action: Run first novelty/terminology scan.
- Owner: AGENT
- Due: TO_DEFINE

### Recently completed
- CADA-0001 — workspace scaffold created.

### Management sync
- Provider: {pm or 'NONE / TO DETECT'}
- Container: not initialized
- Last sync: never
- Conflicts: none

## 17. Scientific governance
- Material decisions: none yet
- Next human validation gate: GATE-0001 — Question & contribution
- Frozen snapshots: none yet
- Gate policy: routine actions remain autonomous; approval is requested only when a required gate becomes READY
""",encoding="utf-8")

    prot=root/"00_Gestao_e_Continuidade/PROTOCOLO.md"
    if not prot.exists():
        prot.write_text(f"""# PROTOCOLO — {a.name}

## Original research input
{a.problem or '[TO DEFINE]'}

## Current research question
[TO REFINE]

## Objective
[TO REFINE]

## Intended contribution
[TO REFINE AFTER NOVELTY AUDIT]

## Article/review design
{a.article_type}

## Method route and coherence profile
- Proposed route: {method_route}
- Human confirmation: PENDING_HUMAN_DECISION
- Canonical planning profile: 00_Gestao_e_Continuidade/METHOD_PROFILE.json
- Evidence of executed collection, analysis or evaluation: NOT_EXECUTED
- Method-specific controls: consult the route profile; do not imply execution of research.

## Target journal / editorial contract
- Target journal: {target_journal or 'TO_DEFINE'}
- Construction mode: {journal_mode}
- Journal profile status: {journal_profile_status}
- Guidelines source: {journal_guidelines or 'not supplied'}
- Template/layout source: {journal_template or 'not supplied'}
- Scientific boundary: editorial rules may shape presentation/architecture, never findings or evidence.

## Scope and exclusions
[TO DEFINE]

## Databases and source roles
[TO DEFINE WHEN RELEVANT TO THE CHOSEN METHOD; NOT AN AUTOMATIC REVIEW PROTOCOL]

## Date/language/document-type rules
[TO DEFINE]

## Inclusion criteria
[TO DEFINE]

## Exclusion criteria
[TO DEFINE]

## Search families
[TO DEFINE AND VERSION]

## Screening and full-text rules
[TO DEFINE IF THIS STUDY USES BIBLIOGRAPHIC ELIGIBILITY/SCREENING]

## Synthesis/stopping rule
[TO DEFINE PER METHOD ROUTE: theoretical synthesis, empirical analysis, integration or artefact evaluation]
""",encoding="utf-8")

    # Visual XLSX generation is strictly after durable core verification.
    # A failed optional display must not prevent the research protocol from existing.
    issues=core_issues(root)
    cfg_data=json.loads(cfg.read_text(encoding="utf-8"))
    if issues:
        cfg_data["status"]="INITIALIZATION_BLOCKED"
        cfg_data["local_core_status"]="INVALID"
        atomic_write_text(cfg, json.dumps(cfg_data,ensure_ascii=False,indent=2)+"\n")
        for issue in issues:
            print("CORE_INVALID: "+issue,file=sys.stderr)
        return 2

    mark_core_ready(root)
    cfg_data["status"]="INITIALIZED"
    cfg_data["local_core_status"]="VERIFIED"
    cfg_data["visual_matrix_status"]="PENDING_GENERATION"
    cfg_data["visual_matrix_last_attempt"]=date.today().isoformat()
    atomic_write_text(cfg, json.dumps(cfg_data,ensure_ascii=False,indent=2)+"\n")

    try:
        matrix_status="SKIPPED_PRIVATE_STAGING" if a.skip_visual else build_optional_visual_matrix(
            root,a,target_journal=target_journal,journal_mode=journal_mode,
            journal_profile_status=journal_profile_status,pm=pm)
    except OSError:
        matrix_status="PENDING_FILESYSTEM_ERROR"
    cfg_data["visual_matrix_status"]=matrix_status
    cfg_data["visual_matrix_last_attempt"]=date.today().isoformat()
    atomic_write_text(cfg, json.dumps(cfg_data,ensure_ascii=False,indent=2)+"\n")
    print(root)
    print(f"matrix_status={matrix_status}")
    print("init_result_json=" + json.dumps({
        "schema": "MEU_ARTIGO_INIT_RESULT_V1",
        "project_root": str(root),
        "local_core_status": cfg_data["local_core_status"],
        "visual_matrix_status": matrix_status,
        "storage_mode": storage_mode,
        "canonical_storage_backend": cfg_data["canonical_storage_backend"],
        "drive_sync_verified_in_this_execution": False,
        "human_scientific_gates_approved_by_initializer": False
    }, ensure_ascii=False, sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
