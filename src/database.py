"""Lapisan basis data SQLite untuk Sistem Manajemen Risiko Terintegrasi (ISO 31000 & IMS).

Menyediakan inisialisasi skema, seeding otomatis, operasi CRUD lengkap,
kalkulasi status KRI dan Risk Appetite, backup/restore JSON, serta Audit Trail.
"""

from __future__ import annotations

import contextlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import pandas as pd

from src.iso_standards import (
    ISO31000_MATURITY_DIMENSIONS,
    ISO_STANDARDS_CATALOG,
    classify_risk_score,
)
from src.seed_data import (
    CONTEXT_ITEMS_SEED,
    INCIDENTS_SEED,
    KRIS_SEED,
    MATURITY_SEED,
    ORG_PROFILE_SEED,
    RISK_APPETITE_SEED,
    RISKS_SEED,
    STAKEHOLDERS_SEED,
    TREATMENTS_SEED,
)

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "erm_iso31000.db"


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _today_str() -> str:
    return datetime.now().strftime("%Y-%m-%d")


class ERMDatabase:
    """Repository SQLite untuk seluruh data ERM ISO 31000 & IMS."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._seed_if_empty()
        self._sanitize_legacy_seed_names()

    def _sanitize_legacy_seed_names(self) -> None:
        """Otomatis mengganti nama simulasi lama pada database yang sudah terbentuk sebelumnya."""
        pic_replacements = {
            "Budi Santoso (IT Security Lead)": "Pengguna Dummy A (IT Security Lead)",
            "Dina Kusuma (Infra & DRP Manager)": "Pengguna Dummy B (Infra & DRP Manager)",
            "Rizal Ramadhan (Strategic Sourcing)": "Pengguna Dummy C (Strategic Sourcing)",
            "Siti Rahmawati (DPO)": "Pengguna Dummy D (DPO)",
            "Agus Pratama (HSE Manager)": "Pengguna Dummy E (HSE Manager)",
            "Nadia Putri (Treasury Manager)": "Pengguna Dummy F (Treasury Manager)",
            "Fajar Nugroho (Head of Digital PMO)": "Pengguna Dummy G (Head of Digital PMO)",
            "Arif Hidayat (BCM Coordinator)": "Pengguna Dummy H (BCM Coordinator)",
            "Dewi Lestari (Internal Audit Lead)": "Pengguna Dummy I (Internal Audit Lead)",
            "Larasati Wibowo (Talent Lead)": "Pengguna Dummy J (Talent Lead)",
        }
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE org_profile
                SET org_name = 'PT Contoh Korporasi (Simulasi)'
                WHERE org_name LIKE '%Nusantara%'
                """
            )
            conn.execute(
                """
                UPDATE org_profile
                SET cro_name = 'Pejabat CRO Simulasi (Dummy)'
                WHERE cro_name LIKE '%Hendra%' OR cro_name LIKE '%Wijaya%'
                """
            )
            for old_pic, new_pic in pic_replacements.items():
                conn.execute("UPDATE treatments SET pic = ? WHERE pic = ?", (new_pic, old_pic))
            conn.execute(
                """
                UPDATE audit_logs
                SET entity_ref = 'PT Contoh Korporasi (Simulasi)'
                WHERE entity_ref LIKE '%Nusantara%'
                """
            )
            conn.execute(
                """
                UPDATE audit_logs
                SET actor_name = 'Pejabat CRO Simulasi (Dummy)'
                WHERE actor_name LIKE '%Hendra%' OR actor_name LIKE '%Wijaya%'
                """
            )

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS org_profile (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    org_name TEXT NOT NULL,
                    industry TEXT NOT NULL,
                    period TEXT NOT NULL,
                    cro_name TEXT NOT NULL,
                    strategic_objectives TEXT NOT NULL,
                    erm_policy TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS risk_appetite (
                    category TEXT PRIMARY KEY,
                    appetite_max INTEGER NOT NULL,
                    tolerance_max INTEGER NOT NULL,
                    stance TEXT NOT NULL,
                    statement TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS context_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    framework TEXT NOT NULL,
                    dimension TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    impact_direction TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS stakeholders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    group_type TEXT NOT NULL,
                    interest_level TEXT NOT NULL,
                    influence_level TEXT NOT NULL,
                    communication_channel TEXT NOT NULL,
                    frequency TEXT NOT NULL,
                    expectations TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS risks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    risk_code TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    business_unit TEXT NOT NULL,
                    risk_owner TEXT NOT NULL,
                    objective_affected TEXT NOT NULL,
                    causes TEXT NOT NULL,
                    event_description TEXT NOT NULL,
                    consequences TEXT NOT NULL,
                    preventive_controls TEXT NOT NULL,
                    mitigative_controls TEXT NOT NULL,
                    control_effectiveness TEXT NOT NULL,
                    inherent_l INTEGER NOT NULL,
                    inherent_i INTEGER NOT NULL,
                    residual_l INTEGER NOT NULL,
                    residual_i INTEGER NOT NULL,
                    target_l INTEGER NOT NULL,
                    target_i INTEGER NOT NULL,
                    financial_exposure_idr REAL NOT NULL DEFAULT 0,
                    treatment_option TEXT NOT NULL,
                    iso_standards TEXT NOT NULL,
                    iso_clauses TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Aktif',
                    fmea_severity INTEGER NOT NULL DEFAULT 5,
                    fmea_occurrence INTEGER NOT NULL DEFAULT 5,
                    fmea_detection INTEGER NOT NULL DEFAULT 5,
                    last_reviewed TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS treatments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    risk_id INTEGER NOT NULL,
                    action_code TEXT UNIQUE NOT NULL,
                    action_title TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    pic TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    budget_idr_m REAL NOT NULL DEFAULT 0,
                    expected_exposure_reduction_idr_m REAL NOT NULL DEFAULT 0,
                    progress_pct INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'Belum Mulai',
                    evidence_notes TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (risk_id) REFERENCES risks(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS kris (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    risk_id INTEGER NOT NULL,
                    kri_code TEXT UNIQUE NOT NULL,
                    kri_name TEXT NOT NULL,
                    metric_unit TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    green_threshold REAL NOT NULL,
                    amber_threshold REAL NOT NULL,
                    red_threshold REAL NOT NULL,
                    current_value REAL NOT NULL,
                    previous_value REAL NOT NULL,
                    owner TEXT NOT NULL,
                    frequency TEXT NOT NULL,
                    last_updated TEXT NOT NULL,
                    FOREIGN KEY (risk_id) REFERENCES risks(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    risk_id INTEGER,
                    incident_code TEXT UNIQUE NOT NULL,
                    incident_date TEXT NOT NULL,
                    title TEXT NOT NULL,
                    business_unit TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    actual_loss_idr_m REAL NOT NULL DEFAULT 0,
                    root_cause TEXT NOT NULL,
                    immediate_action TEXT NOT NULL,
                    lessons_learned TEXT NOT NULL,
                    iso_impacted TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reported_by TEXT NOT NULL,
                    FOREIGN KEY (risk_id) REFERENCES risks(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS maturity_assessments (
                    dimension_code TEXT PRIMARY KEY,
                    current_score INTEGER NOT NULL,
                    target_score INTEGER NOT NULL,
                    evidence TEXT NOT NULL,
                    improvement_plan TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    actor_role TEXT NOT NULL,
                    actor_name TEXT NOT NULL,
                    module TEXT NOT NULL,
                    action TEXT NOT NULL,
                    entity_ref TEXT NOT NULL,
                    details TEXT NOT NULL
                );
                """
            )

    def _seed_if_empty(self) -> None:
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM risks").fetchone()[0]
            if count > 0:
                return
            self._populate_seed_data(conn)

    def _populate_seed_data(self, conn: sqlite3.Connection) -> None:
        now = _now_str()
        conn.execute(
            """
            INSERT OR REPLACE INTO org_profile
            (id, org_name, industry, period, cro_name, strategic_objectives, erm_policy, updated_at)
            VALUES (1, :org_name, :industry, :period, :cro_name, :strategic_objectives, :erm_policy, :updated_at)
            """,
            {**ORG_PROFILE_SEED, "updated_at": now},
        )

        for item in RISK_APPETITE_SEED:
            conn.execute(
                """
                INSERT OR REPLACE INTO risk_appetite
                (category, appetite_max, tolerance_max, stance, statement, updated_at)
                VALUES (:category, :appetite_max, :tolerance_max, :stance, :statement, :updated_at)
                """,
                {**item, "updated_at": now},
            )

        for ctx in CONTEXT_ITEMS_SEED:
            conn.execute(
                """
                INSERT INTO context_items
                (framework, dimension, title, description, impact_direction, priority, created_at)
                VALUES (:framework, :dimension, :title, :description, :impact_direction, :priority, :created_at)
                """,
                {**ctx, "created_at": now},
            )

        for stkh in STAKEHOLDERS_SEED:
            conn.execute(
                """
                INSERT INTO stakeholders
                (name, group_type, interest_level, influence_level, communication_channel, frequency, expectations)
                VALUES (:name, :group_type, :interest_level, :influence_level, :communication_channel, :frequency, :expectations)
                """,
                stkh,
            )

        code_to_id: Dict[str, int] = {}
        for r in RISKS_SEED:
            cur = conn.execute(
                """
                INSERT INTO risks (
                    risk_code, title, category, business_unit, risk_owner, objective_affected,
                    causes, event_description, consequences, preventive_controls, mitigative_controls,
                    control_effectiveness, inherent_l, inherent_i, residual_l, residual_i,
                    target_l, target_i, financial_exposure_idr, treatment_option, iso_standards,
                    iso_clauses, status, fmea_severity, fmea_occurrence, fmea_detection,
                    last_reviewed, created_at, updated_at
                ) VALUES (
                    :risk_code, :title, :category, :business_unit, :risk_owner, :objective_affected,
                    :causes, :event_description, :consequences, :preventive_controls, :mitigative_controls,
                    :control_effectiveness, :inherent_l, :inherent_i, :residual_l, :residual_i,
                    :target_l, :target_i, :financial_exposure_idr, :treatment_option, :iso_standards,
                    :iso_clauses, :status, :fmea_severity, :fmea_occurrence, :fmea_detection,
                    :last_reviewed, :created_at, :updated_at
                )
                """,
                {**r, "created_at": now, "updated_at": now},
            )
            code_to_id[r["risk_code"]] = int(cur.lastrowid)

        for trt in TREATMENTS_SEED:
            rid = code_to_id[trt["risk_code"]]
            conn.execute(
                """
                INSERT INTO treatments (
                    risk_id, action_code, action_title, action_type, pic, due_date,
                    budget_idr_m, expected_exposure_reduction_idr_m, progress_pct,
                    status, evidence_notes, updated_at
                ) VALUES (
                    :risk_id, :action_code, :action_title, :action_type, :pic, :due_date,
                    :budget_idr_m, :expected_exposure_reduction_idr_m, :progress_pct,
                    :status, :evidence_notes, :updated_at
                )
                """,
                {**trt, "risk_id": rid, "updated_at": now},
            )

        for kri in KRIS_SEED:
            rid = code_to_id[kri["risk_code"]]
            conn.execute(
                """
                INSERT INTO kris (
                    risk_id, kri_code, kri_name, metric_unit, direction,
                    green_threshold, amber_threshold, red_threshold,
                    current_value, previous_value, owner, frequency, last_updated
                ) VALUES (
                    :risk_id, :kri_code, :kri_name, :metric_unit, :direction,
                    :green_threshold, :amber_threshold, :red_threshold,
                    :current_value, :previous_value, :owner, :frequency, :last_updated
                )
                """,
                {**kri, "risk_id": rid},
            )

        for inc in INCIDENTS_SEED:
            rid = code_to_id.get(inc["risk_code"])
            conn.execute(
                """
                INSERT INTO incidents (
                    risk_id, incident_code, incident_date, title, business_unit, severity,
                    actual_loss_idr_m, root_cause, immediate_action, lessons_learned,
                    iso_impacted, status, reported_by
                ) VALUES (
                    :risk_id, :incident_code, :incident_date, :title, :business_unit, :severity,
                    :actual_loss_idr_m, :root_cause, :immediate_action, :lessons_learned,
                    :iso_impacted, :status, :reported_by
                )
                """,
                {**inc, "risk_id": rid},
            )

        for m in MATURITY_SEED:
            conn.execute(
                """
                INSERT OR REPLACE INTO maturity_assessments
                (dimension_code, current_score, target_score, evidence, improvement_plan, updated_at)
                VALUES (:dimension_code, :current_score, :target_score, :evidence, :improvement_plan, :updated_at)
                """,
                {**m, "updated_at": now},
            )

        conn.execute(
            """
            INSERT INTO audit_logs (timestamp, actor_role, actor_name, module, action, entity_ref, details)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now,
                "Sistem",
                "Inisialisasi ERM",
                "Database",
                "SEED",
                "PT Contoh Korporasi (Simulasi)",
                "Inisialisasi data korporasi terintegrasi (14 risiko, 11 mitigasi, 9 KRI, 4 insiden, 14 dimensi maturitas ISO 31000).",
            ),
        )

    def reset_to_seed(self, actor_role: str = "Chief Risk Officer (CRO)", actor_name: str = "Admin") -> None:
        with self._connect() as conn:
            for tbl in [
                "treatments",
                "kris",
                "incidents",
                "risks",
                "context_items",
                "stakeholders",
                "risk_appetite",
                "maturity_assessments",
                "org_profile",
                "audit_logs",
            ]:
                conn.execute(f"DELETE FROM {tbl};")
            self._populate_seed_data(conn)
            conn.execute(
                """
                INSERT INTO audit_logs (timestamp, actor_role, actor_name, module, action, entity_ref, details)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (_now_str(), actor_role, actor_name, "Sistem", "RESET", "Database", "Database direset ke data contoh korporasi awal."),
            )

    def log_audit(
        self,
        actor_role: str,
        actor_name: str,
        module: str,
        action: str,
        entity_ref: str,
        details: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (timestamp, actor_role, actor_name, module, action, entity_ref, details)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (_now_str(), actor_role, actor_name, module, action, entity_ref, details),
            )

    # ------------------------------------------------------------------
    # PROFIL ORGANISASI & RISK APPETITE (KLAUSUL 5 & 6.3)
    # ------------------------------------------------------------------
    def get_org_profile(self) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM org_profile WHERE id = 1").fetchone()
            return dict(row) if row else dict(ORG_PROFILE_SEED)

    def update_org_profile(self, data: Dict[str, str], actor_role: str, actor_name: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE org_profile
                SET org_name = :org_name, industry = :industry, period = :period,
                    cro_name = :cro_name, strategic_objectives = :strategic_objectives,
                    erm_policy = :erm_policy, updated_at = :updated_at
                WHERE id = 1
                """,
                {**data, "updated_at": _now_str()},
            )
        self.log_audit(actor_role, actor_name, "Konteks & Kerangka", "UPDATE", data["org_name"], "Memperbarui profil organisasi & kebijakan ERM.")

    def get_risk_appetite_df(self) -> pd.DataFrame:
        with self._connect() as conn:
            return pd.read_sql_query("SELECT * FROM risk_appetite ORDER BY category", conn)

    def get_risk_appetite_map(self) -> Dict[str, Dict[str, Any]]:
        df = self.get_risk_appetite_df()
        return {row["category"]: dict(row) for _, row in df.iterrows()}

    def update_risk_appetite(
        self,
        category: str,
        appetite_max: int,
        tolerance_max: int,
        stance: str,
        statement: str,
        actor_role: str,
        actor_name: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO risk_appetite
                (category, appetite_max, tolerance_max, stance, statement, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (category, int(appetite_max), int(tolerance_max), stance, statement, _now_str()),
            )
        self.log_audit(
            actor_role,
            actor_name,
            "Risk Appetite",
            "UPDATE",
            category,
            f"Batas Appetite={appetite_max}, Tolerance={tolerance_max} ({stance}).",
        )

    # ------------------------------------------------------------------
    # KONTEKS (SWOT/PESTLE) & STAKEHOLDER (KLAUSUL 6.2 & 6.3)
    # ------------------------------------------------------------------
    def get_context_items_df(self) -> pd.DataFrame:
        with self._connect() as conn:
            return pd.read_sql_query("SELECT * FROM context_items ORDER BY framework, id", conn)

    def add_context_item(self, data: Dict[str, str], actor_role: str, actor_name: str) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO context_items (framework, dimension, title, description, impact_direction, priority, created_at)
                VALUES (:framework, :dimension, :title, :description, :impact_direction, :priority, :created_at)
                """,
                {**data, "created_at": _now_str()},
            )
            new_id = int(cur.lastrowid)
        self.log_audit(actor_role, actor_name, "Konteks Organisasi", "CREATE", f"{data['framework']}#{new_id}", data["title"])
        return new_id

    def delete_context_item(self, item_id: int, actor_role: str, actor_name: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM context_items WHERE id = ?", (int(item_id),))
        self.log_audit(actor_role, actor_name, "Konteks Organisasi", "DELETE", f"CTX#{item_id}", "Menghapus item konteks SWOT/PESTLE.")

    def get_stakeholders_df(self) -> pd.DataFrame:
        with self._connect() as conn:
            return pd.read_sql_query("SELECT * FROM stakeholders ORDER BY id", conn)

    def add_stakeholder(self, data: Dict[str, str], actor_role: str, actor_name: str) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO stakeholders (name, group_type, interest_level, influence_level, communication_channel, frequency, expectations)
                VALUES (:name, :group_type, :interest_level, :influence_level, :communication_channel, :frequency, :expectations)
                """,
                data,
            )
            new_id = int(cur.lastrowid)
        self.log_audit(actor_role, actor_name, "Komunikasi & Konsultasi", "CREATE", data["name"], f"Pemangku kepentingan {data['group_type']}.")
        return new_id

    def delete_stakeholder(self, stakeholder_id: int, actor_role: str, actor_name: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM stakeholders WHERE id = ?", (int(stakeholder_id),))
        self.log_audit(actor_role, actor_name, "Komunikasi & Konsultasi", "DELETE", f"STKH#{stakeholder_id}", "Menghapus pemangku kepentingan.")

    # ------------------------------------------------------------------
    # REGISTER RISIKO & PENILAIAN (KLAUSUL 6.4)
    # ------------------------------------------------------------------
    def get_risks_df(self) -> pd.DataFrame:
        with self._connect() as conn:
            df = pd.read_sql_query("SELECT * FROM risks ORDER BY (residual_l * residual_i) DESC, risk_code ASC", conn)
        if df.empty:
            return df
        appetite_map = self.get_risk_appetite_map()
        df["inherent_score"] = df["inherent_l"] * df["inherent_i"]
        df["residual_score"] = df["residual_l"] * df["residual_i"]
        df["target_score"] = df["target_l"] * df["target_i"]
        df["inherent_level"] = df["inherent_score"].apply(lambda s: classify_risk_score(int(s)).level)
        df["residual_level"] = df["residual_score"].apply(lambda s: classify_risk_score(int(s)).level)
        df["target_level"] = df["target_score"].apply(lambda s: classify_risk_score(int(s)).level)
        df["risk_reduction_pct"] = (
            ((df["inherent_score"] - df["residual_score"]) / df["inherent_score"].replace(0, 1)) * 100
        ).round(1)
        df["fmea_rpn"] = df["fmea_severity"] * df["fmea_occurrence"] * df["fmea_detection"]

        def _appetite_status(row: pd.Series) -> str:
            cfg = appetite_map.get(row["category"], {"appetite_max": 9, "tolerance_max": 12})
            score = int(row["residual_score"])
            if score > int(cfg["tolerance_max"]):
                return "Melebihi Toleransi"
            if score > int(cfg["appetite_max"]):
                return "Melebihi Appetite"
            return "Dalam Appetite"

        df["appetite_max"] = df["category"].apply(lambda c: int(appetite_map.get(c, {}).get("appetite_max", 9)))
        df["tolerance_max"] = df["category"].apply(lambda c: int(appetite_map.get(c, {}).get("tolerance_max", 12)))
        df["appetite_status"] = df.apply(_appetite_status, axis=1)
        return df

    def generate_next_risk_code(self, category: str) -> str:
        prefix_map = {
            "Strategis": "STR",
            "Operasional": "OPS",
            "Keuangan": "FIN",
            "Kepatuhan & Hukum": "CMP",
            "TI & Keamanan Siber": "CYB",
            "Reputasi & ESG": "REP",
        }
        prefix = prefix_map.get(category, "GEN")
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM risks").fetchone()[0]
            candidate = count + 1
            while True:
                code = f"RSK-{prefix}-{candidate:03d}"
                exists = conn.execute("SELECT 1 FROM risks WHERE risk_code = ?", (code,)).fetchone()
                if not exists:
                    return code
                candidate += 1

    def upsert_risk(self, data: Dict[str, Any], actor_role: str, actor_name: str, risk_id: Optional[int] = None) -> int:
        now = _now_str()
        payload = {
            "risk_code": data["risk_code"].strip().upper(),
            "title": data["title"].strip(),
            "category": data["category"],
            "business_unit": data["business_unit"],
            "risk_owner": data["risk_owner"].strip(),
            "objective_affected": data.get("objective_affected", "").strip(),
            "causes": data.get("causes", "").strip(),
            "event_description": data.get("event_description", "").strip(),
            "consequences": data.get("consequences", "").strip(),
            "preventive_controls": data.get("preventive_controls", "").strip(),
            "mitigative_controls": data.get("mitigative_controls", "").strip(),
            "control_effectiveness": data.get("control_effectiveness", "Cukup Efektif"),
            "inherent_l": int(data["inherent_l"]),
            "inherent_i": int(data["inherent_i"]),
            "residual_l": int(data["residual_l"]),
            "residual_i": int(data["residual_i"]),
            "target_l": int(data["target_l"]),
            "target_i": int(data["target_i"]),
            "financial_exposure_idr": float(data.get("financial_exposure_idr", 0.0)),
            "treatment_option": data["treatment_option"],
            "iso_standards": data.get("iso_standards", "ISO 31000:2018"),
            "iso_clauses": data.get("iso_clauses", "ISO 31000 Kl. 6.4"),
            "status": data.get("status", "Aktif"),
            "fmea_severity": int(data.get("fmea_severity", 5)),
            "fmea_occurrence": int(data.get("fmea_occurrence", 5)),
            "fmea_detection": int(data.get("fmea_detection", 5)),
            "last_reviewed": data.get("last_reviewed", _today_str()),
            "updated_at": now,
        }
        with self._connect() as conn:
            if risk_id is None:
                payload["created_at"] = now
                cur = conn.execute(
                    """
                    INSERT INTO risks (
                        risk_code, title, category, business_unit, risk_owner, objective_affected,
                        causes, event_description, consequences, preventive_controls, mitigative_controls,
                        control_effectiveness, inherent_l, inherent_i, residual_l, residual_i,
                        target_l, target_i, financial_exposure_idr, treatment_option, iso_standards,
                        iso_clauses, status, fmea_severity, fmea_occurrence, fmea_detection,
                        last_reviewed, created_at, updated_at
                    ) VALUES (
                        :risk_code, :title, :category, :business_unit, :risk_owner, :objective_affected,
                        :causes, :event_description, :consequences, :preventive_controls, :mitigative_controls,
                        :control_effectiveness, :inherent_l, :inherent_i, :residual_l, :residual_i,
                        :target_l, :target_i, :financial_exposure_idr, :treatment_option, :iso_standards,
                        :iso_clauses, :status, :fmea_severity, :fmea_occurrence, :fmea_detection,
                        :last_reviewed, :created_at, :updated_at
                    )
                    """,
                    payload,
                )
                saved_id = int(cur.lastrowid)
                action = "CREATE"
            else:
                payload["id"] = int(risk_id)
                conn.execute(
                    """
                    UPDATE risks SET
                        risk_code=:risk_code, title=:title, category=:category, business_unit=:business_unit,
                        risk_owner=:risk_owner, objective_affected=:objective_affected, causes=:causes,
                        event_description=:event_description, consequences=:consequences,
                        preventive_controls=:preventive_controls, mitigative_controls=:mitigative_controls,
                        control_effectiveness=:control_effectiveness, inherent_l=:inherent_l, inherent_i=:inherent_i,
                        residual_l=:residual_l, residual_i=:residual_i, target_l=:target_l, target_i=:target_i,
                        financial_exposure_idr=:financial_exposure_idr, treatment_option=:treatment_option,
                        iso_standards=:iso_standards, iso_clauses=:iso_clauses, status=:status,
                        fmea_severity=:fmea_severity, fmea_occurrence=:fmea_occurrence, fmea_detection=:fmea_detection,
                        last_reviewed=:last_reviewed, updated_at=:updated_at
                    WHERE id=:id
                    """,
                    payload,
                )
                saved_id = int(risk_id)
                action = "UPDATE"

        res_score = payload["residual_l"] * payload["residual_i"]
        self.log_audit(
            actor_role,
            actor_name,
            "Register Risiko",
            action,
            payload["risk_code"],
            f"{payload['title']} | Residual={res_score} ({classify_risk_score(res_score).level})",
        )
        return saved_id

    def update_risk_fmea(
        self,
        risk_id: int,
        severity: int,
        occurrence: int,
        detection: int,
        actor_role: str,
        actor_name: str,
    ) -> None:
        with self._connect() as conn:
            row = conn.execute("SELECT risk_code FROM risks WHERE id = ?", (int(risk_id),)).fetchone()
            code = row["risk_code"] if row else f"ID#{risk_id}"
            conn.execute(
                """
                UPDATE risks
                SET fmea_severity = ?, fmea_occurrence = ?, fmea_detection = ?, updated_at = ?
                WHERE id = ?
                """,
                (int(severity), int(occurrence), int(detection), _now_str(), int(risk_id)),
            )
        rpn = int(severity) * int(occurrence) * int(detection)
        self.log_audit(actor_role, actor_name, "ISO 31010 FMEA", "UPDATE", code, f"S={severity}, O={occurrence}, D={detection} => RPN={rpn}")

    def delete_risk(self, risk_id: int, actor_role: str, actor_name: str) -> None:
        with self._connect() as conn:
            row = conn.execute("SELECT risk_code, title FROM risks WHERE id = ?", (int(risk_id),)).fetchone()
            code = row["risk_code"] if row else f"ID#{risk_id}"
            title = row["title"] if row else ""
            conn.execute("DELETE FROM risks WHERE id = ?", (int(risk_id),))
        self.log_audit(actor_role, actor_name, "Register Risiko", "DELETE", code, f"Menghapus risiko: {title}")

    # ------------------------------------------------------------------
    # PERLAKUAN RISIKO / MITIGASI (KLAUSUL 6.5)
    # ------------------------------------------------------------------
    def get_treatments_df(self) -> pd.DataFrame:
        with self._connect() as conn:
            df = pd.read_sql_query(
                """
                SELECT t.*, r.risk_code, r.title AS risk_title, r.category, r.business_unit
                FROM treatments t
                JOIN risks r ON t.risk_id = r.id
                ORDER BY t.due_date ASC, t.action_code ASC
                """,
                conn,
            )
        if not df.empty:
            df["rosi_pct"] = (
                ((df["expected_exposure_reduction_idr_m"] - df["budget_idr_m"]) / df["budget_idr_m"].replace(0, 1))
                * 100
            ).round(1)
        return df

    def add_treatment(self, data: Dict[str, Any], actor_role: str, actor_name: str) -> int:
        now = _now_str()
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM treatments").fetchone()[0]
            action_code = data.get("action_code") or f"TRT-{count + 1:03d}"
            while conn.execute("SELECT 1 FROM treatments WHERE action_code = ?", (action_code,)).fetchone():
                count += 1
                action_code = f"TRT-{count + 1:03d}"
            cur = conn.execute(
                """
                INSERT INTO treatments (
                    risk_id, action_code, action_title, action_type, pic, due_date,
                    budget_idr_m, expected_exposure_reduction_idr_m, progress_pct,
                    status, evidence_notes, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(data["risk_id"]),
                    action_code,
                    data["action_title"].strip(),
                    data["action_type"],
                    data["pic"].strip(),
                    str(data["due_date"]),
                    float(data.get("budget_idr_m", 0.0)),
                    float(data.get("expected_exposure_reduction_idr_m", 0.0)),
                    int(data.get("progress_pct", 0)),
                    data.get("status", "Belum Mulai"),
                    data.get("evidence_notes", "").strip(),
                    now,
                ),
            )
            new_id = int(cur.lastrowid)
        self.log_audit(actor_role, actor_name, "Perlakuan Risiko", "CREATE", action_code, data["action_title"])
        return new_id

    def update_treatment_progress(
        self,
        treatment_id: int,
        progress_pct: int,
        status: str,
        evidence_notes: str,
        actor_role: str,
        actor_name: str,
    ) -> None:
        with self._connect() as conn:
            row = conn.execute("SELECT action_code FROM treatments WHERE id = ?", (int(treatment_id),)).fetchone()
            code = row["action_code"] if row else f"TRT#{treatment_id}"
            conn.execute(
                """
                UPDATE treatments
                SET progress_pct = ?, status = ?, evidence_notes = ?, updated_at = ?
                WHERE id = ?
                """,
                (int(progress_pct), status, evidence_notes.strip(), _now_str(), int(treatment_id)),
            )
        self.log_audit(actor_role, actor_name, "Perlakuan Risiko", "UPDATE", code, f"Progres={progress_pct}%, Status={status}")

    def delete_treatment(self, treatment_id: int, actor_role: str, actor_name: str) -> None:
        with self._connect() as conn:
            row = conn.execute("SELECT action_code FROM treatments WHERE id = ?", (int(treatment_id),)).fetchone()
            code = row["action_code"] if row else f"TRT#{treatment_id}"
            conn.execute("DELETE FROM treatments WHERE id = ?", (int(treatment_id),))
        self.log_audit(actor_role, actor_name, "Perlakuan Risiko", "DELETE", code, "Menghapus rencana perlakuan risiko.")

    # ------------------------------------------------------------------
    # KRI MONITORING (KLAUSUL 6.6)
    # ------------------------------------------------------------------
    @staticmethod
    def evaluate_kri_status(
        current_value: float,
        direction: str,
        green_threshold: float,
        amber_threshold: float,
        red_threshold: float,
    ) -> str:
        """Evaluasi status KRI: Hijau (Aman), Kuning (Waspada), Merah (Kritis)."""
        val = float(current_value)
        if direction == "lower_better":
            if val >= float(red_threshold):
                return "Merah (Kritis)"
            if val >= float(amber_threshold):
                return "Kuning (Waspada)"
            return "Hijau (Aman)"
        else:  # higher_better
            if val <= float(red_threshold):
                return "Merah (Kritis)"
            if val <= float(amber_threshold):
                return "Kuning (Waspada)"
            return "Hijau (Aman)"

    def get_kris_df(self) -> pd.DataFrame:
        with self._connect() as conn:
            df = pd.read_sql_query(
                """
                SELECT k.*, r.risk_code, r.title AS risk_title, r.category
                FROM kris k
                JOIN risks r ON k.risk_id = r.id
                ORDER BY k.kri_code ASC
                """,
                conn,
            )
        if not df.empty:
            df["kri_status"] = df.apply(
                lambda row: self.evaluate_kri_status(
                    row["current_value"],
                    row["direction"],
                    row["green_threshold"],
                    row["amber_threshold"],
                    row["red_threshold"],
                ),
                axis=1,
            )

            def _trend(row: pd.Series) -> str:
                diff = float(row["current_value"]) - float(row["previous_value"])
                if abs(diff) < 1e-9:
                    return "Stabil"
                improving = (diff < 0) if row["direction"] == "lower_better" else (diff > 0)
                return "Membaik" if improving else "Memburuk"

            df["trend"] = df.apply(_trend, axis=1)
        return df

    def add_kri(self, data: Dict[str, Any], actor_role: str, actor_name: str) -> int:
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM kris").fetchone()[0]
            kri_code = data.get("kri_code") or f"KRI-{count + 1:03d}"
            while conn.execute("SELECT 1 FROM kris WHERE kri_code = ?", (kri_code,)).fetchone():
                count += 1
                kri_code = f"KRI-{count + 1:03d}"
            cur = conn.execute(
                """
                INSERT INTO kris (
                    risk_id, kri_code, kri_name, metric_unit, direction,
                    green_threshold, amber_threshold, red_threshold,
                    current_value, previous_value, owner, frequency, last_updated
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(data["risk_id"]),
                    kri_code,
                    data["kri_name"].strip(),
                    data["metric_unit"].strip(),
                    data["direction"],
                    float(data["green_threshold"]),
                    float(data["amber_threshold"]),
                    float(data["red_threshold"]),
                    float(data["current_value"]),
                    float(data.get("previous_value", data["current_value"])),
                    data["owner"].strip(),
                    data["frequency"],
                    _today_str(),
                ),
            )
            new_id = int(cur.lastrowid)
        self.log_audit(actor_role, actor_name, "Pemantauan KRI", "CREATE", kri_code, data["kri_name"])
        return new_id

    def update_kri_value(self, kri_id: int, new_value: float, actor_role: str, actor_name: str) -> None:
        with self._connect() as conn:
            row = conn.execute("SELECT kri_code, current_value FROM kris WHERE id = ?", (int(kri_id),)).fetchone()
            if not row:
                return
            conn.execute(
                """
                UPDATE kris
                SET previous_value = ?, current_value = ?, last_updated = ?
                WHERE id = ?
                """,
                (float(row["current_value"]), float(new_value), _today_str(), int(kri_id)),
            )
            code = row["kri_code"]
            prev = row["current_value"]
        self.log_audit(actor_role, actor_name, "Pemantauan KRI", "UPDATE", code, f"Nilai diperbarui: {prev} -> {new_value}")

    # ------------------------------------------------------------------
    # INSIDEN & LOSS EVENT DATABASE (KLAUSUL 6.6 & 6.7)
    # ------------------------------------------------------------------
    def get_incidents_df(self) -> pd.DataFrame:
        with self._connect() as conn:
            return pd.read_sql_query(
                """
                SELECT i.*, COALESCE(r.risk_code, '-') AS risk_code, COALESCE(r.title, 'Risiko Baru / Belum Dipetakan') AS risk_title
                FROM incidents i
                LEFT JOIN risks r ON i.risk_id = r.id
                ORDER BY i.incident_date DESC, i.id DESC
                """,
                conn,
            )

    def add_incident(self, data: Dict[str, Any], actor_role: str, actor_name: str) -> int:
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
            year = datetime.now().year
            inc_code = data.get("incident_code") or f"INC-{year}-{count + 1:03d}"
            while conn.execute("SELECT 1 FROM incidents WHERE incident_code = ?", (inc_code,)).fetchone():
                count += 1
                inc_code = f"INC-{year}-{count + 1:03d}"
            cur = conn.execute(
                """
                INSERT INTO incidents (
                    risk_id, incident_code, incident_date, title, business_unit, severity,
                    actual_loss_idr_m, root_cause, immediate_action, lessons_learned,
                    iso_impacted, status, reported_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(data["risk_id"]) if data.get("risk_id") else None,
                    inc_code,
                    str(data["incident_date"]),
                    data["title"].strip(),
                    data["business_unit"],
                    data["severity"],
                    float(data.get("actual_loss_idr_m", 0.0)),
                    data["root_cause"].strip(),
                    data["immediate_action"].strip(),
                    data["lessons_learned"].strip(),
                    data.get("iso_impacted", "ISO 31000:2018"),
                    data.get("status", "Terbuka"),
                    data.get("reported_by", actor_name).strip(),
                ),
            )
            new_id = int(cur.lastrowid)
        self.log_audit(actor_role, actor_name, "Manajemen Insiden", "CREATE", inc_code, f"{data['title']} ({data['severity']})")
        return new_id

    def update_incident_status(self, incident_id: int, status: str, lessons_learned: str, actor_role: str, actor_name: str) -> None:
        with self._connect() as conn:
            row = conn.execute("SELECT incident_code FROM incidents WHERE id = ?", (int(incident_id),)).fetchone()
            code = row["incident_code"] if row else f"INC#{incident_id}"
            conn.execute(
                "UPDATE incidents SET status = ?, lessons_learned = ? WHERE id = ?",
                (status, lessons_learned.strip(), int(incident_id)),
            )
        self.log_audit(actor_role, actor_name, "Manajemen Insiden", "UPDATE", code, f"Status={status}")

    # ------------------------------------------------------------------
    # MATURITAS ISO 31000 (KLAUSUL 4 & 5)
    # ------------------------------------------------------------------
    def get_maturity_df(self) -> pd.DataFrame:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM maturity_assessments").fetchall()
            stored = {r["dimension_code"]: dict(r) for r in rows}

        records: List[Dict[str, Any]] = []
        for dim in ISO31000_MATURITY_DIMENSIONS:
            item = stored.get(dim["code"], {})
            curr = int(item.get("current_score", 3))
            targ = int(item.get("target_score", 4))
            records.append(
                {
                    "dimension_code": dim["code"],
                    "group": dim["group"],
                    "name": dim["name"],
                    "desc": dim["desc"],
                    "current_score": curr,
                    "target_score": targ,
                    "gap": max(0, targ - curr),
                    "evidence": item.get("evidence", ""),
                    "improvement_plan": item.get("improvement_plan", ""),
                    "updated_at": item.get("updated_at", ""),
                }
            )
        return pd.DataFrame(records)

    def update_maturity(
        self,
        dimension_code: str,
        current_score: int,
        target_score: int,
        evidence: str,
        improvement_plan: str,
        actor_role: str,
        actor_name: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO maturity_assessments
                (dimension_code, current_score, target_score, evidence, improvement_plan, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (dimension_code, int(current_score), int(target_score), evidence.strip(), improvement_plan.strip(), _now_str()),
            )
        self.log_audit(
            actor_role,
            actor_name,
            "Maturitas ISO 31000",
            "UPDATE",
            dimension_code,
            f"Skor={current_score}/5, Target={target_score}/5",
        )

    # ------------------------------------------------------------------
    # AUDIT LOGS, KPI RINGKASAN & BACKUP JSON
    # ------------------------------------------------------------------
    def get_audit_logs_df(self, limit: int = 200) -> pd.DataFrame:
        with self._connect() as conn:
            return pd.read_sql_query(
                "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?",
                conn,
                params=(int(limit),),
            )

    def get_ims_coverage_df(self) -> pd.DataFrame:
        risks_df = self.get_risks_df()
        rows: List[Dict[str, Any]] = []
        for std_name, meta in ISO_STANDARDS_CATALOG.items():
            if risks_df.empty:
                matched = risks_df
            else:
                matched = risks_df[risks_df["iso_standards"].str.contains(std_name, regex=False, na=False)]
            high_extreme = int((matched["residual_score"] >= 10).sum()) if not matched.empty else 0
            breach = int((matched["appetite_status"] != "Dalam Appetite").sum()) if not matched.empty else 0
            avg_res = round(float(matched["residual_score"].mean()), 2) if not matched.empty else 0.0
            total_exp = round(float(matched["financial_exposure_idr"].sum()), 1) if not matched.empty else 0.0
            rows.append(
                {
                    "Standar ISO": std_name,
                    "Nama Singkat": meta["short_name"],
                    "Domain": meta["domain"],
                    "Jumlah Risiko": int(len(matched)),
                    "Tinggi / Ekstrem": high_extreme,
                    "Melebihi Appetite": breach,
                    "Rata-rata Skor Residual": avg_res,
                    "Eksposur Finansial (Rp Juta)": total_exp,
                }
            )
        return pd.DataFrame(rows)

    def get_executive_summary(self) -> Dict[str, Any]:
        risks = self.get_risks_df()
        treatments = self.get_treatments_df()
        kris = self.get_kris_df()
        incidents = self.get_incidents_df()
        maturity = self.get_maturity_df()

        total_risks = int(len(risks))
        active_risks = int((risks["status"] != "Ditutup").sum()) if total_risks else 0
        high_extreme = int((risks["residual_score"] >= 10).sum()) if total_risks else 0
        extreme_count = int((risks["residual_score"] >= 16).sum()) if total_risks else 0
        appetite_breach = int((risks["appetite_status"] != "Dalam Appetite").sum()) if total_risks else 0
        avg_inherent = round(float(risks["inherent_score"].mean()), 2) if total_risks else 0.0
        avg_residual = round(float(risks["residual_score"].mean()), 2) if total_risks else 0.0
        avg_target = round(float(risks["target_score"].mean()), 2) if total_risks else 0.0
        total_exposure = round(float(risks["financial_exposure_idr"].sum()), 1) if total_risks else 0.0

        avg_mitigation = round(float(treatments["progress_pct"].mean()), 1) if not treatments.empty else 0.0
        overdue_treatments = int((treatments["status"] == "Terlambat").sum()) if not treatments.empty else 0
        total_budget = round(float(treatments["budget_idr_m"].sum()), 1) if not treatments.empty else 0.0

        kri_red = int((kris["kri_status"] == "Merah (Kritis)").sum()) if not kris.empty else 0
        kri_amber = int((kris["kri_status"] == "Kuning (Waspada)").sum()) if not kris.empty else 0
        kri_green = int((kris["kri_status"] == "Hijau (Aman)").sum()) if not kris.empty else 0

        total_incidents = int(len(incidents))
        total_actual_loss = round(float(incidents["actual_loss_idr_m"].sum()), 1) if total_incidents else 0.0
        avg_maturity = round(float(maturity["current_score"].mean()), 2) if not maturity.empty else 0.0

        return {
            "total_risks": total_risks,
            "active_risks": active_risks,
            "high_extreme": high_extreme,
            "extreme_count": extreme_count,
            "appetite_breach": appetite_breach,
            "avg_inherent": avg_inherent,
            "avg_residual": avg_residual,
            "avg_target": avg_target,
            "total_exposure_idr_m": total_exposure,
            "total_treatments": int(len(treatments)),
            "avg_mitigation_pct": avg_mitigation,
            "overdue_treatments": overdue_treatments,
            "total_treatment_budget_m": total_budget,
            "kri_red": kri_red,
            "kri_amber": kri_amber,
            "kri_green": kri_green,
            "total_kris": int(len(kris)),
            "total_incidents": total_incidents,
            "total_actual_loss_m": total_actual_loss,
            "avg_maturity": avg_maturity,
        }

    def export_full_json(self) -> str:
        payload = {
            "exported_at": _now_str(),
            "standard": "ISO 31000:2018 + IMS (ISO 9001, ISO 27001, ISO 45001, ISO 22301)",
            "org_profile": self.get_org_profile(),
            "risk_appetite": self.get_risk_appetite_df().to_dict(orient="records"),
            "context_items": self.get_context_items_df().to_dict(orient="records"),
            "stakeholders": self.get_stakeholders_df().to_dict(orient="records"),
            "risks": self.get_risks_df().to_dict(orient="records"),
            "treatments": self.get_treatments_df().to_dict(orient="records"),
            "kris": self.get_kris_df().to_dict(orient="records"),
            "incidents": self.get_incidents_df().to_dict(orient="records"),
            "maturity": self.get_maturity_df().to_dict(orient="records"),
        }
        return json.dumps(payload, indent=2, ensure_ascii=False)
