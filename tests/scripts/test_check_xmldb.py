#!/usr/bin/env python3
"""Unit and integration tests for scripts/check-xmldb --verify-live-catalog.

Covers positive and negative cases for LENGTH, DECIMALS, DEFAULT (including
Moodle DDL's forced DEFAULT '' on NOTNULL char columns such as config.name),
and SEQUENCE on both PostgreSQL and SQLite catalog snapshots.
"""
from __future__ import annotations

import copy
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts/check-xmldb"


def load_check_xmldb():
    loader = SourceFileLoader("check_xmldb_mod", str(SCRIPT_PATH))
    spec = spec_from_loader("check_xmldb_mod", loader)
    assert spec is not None
    mod = module_from_spec(spec)
    loader.exec_module(mod)
    return mod


XMLDB_FIXTURE = """<?xml version="1.0" encoding="UTF-8" ?>
<XMLDB PATH="lib/db" VERSION="20261005" COMMENT="W2.3 check-xmldb fixture">
  <TABLES>
    <TABLE NAME="config">
      <FIELDS>
        <FIELD NAME="id" TYPE="int" LENGTH="10" NOTNULL="true" SEQUENCE="true"/>
        <FIELD NAME="name" TYPE="char" LENGTH="255" NOTNULL="true" SEQUENCE="false"/>
        <FIELD NAME="value" TYPE="text" NOTNULL="true" SEQUENCE="false"/>
      </FIELDS>
      <KEYS>
        <KEY NAME="primary" TYPE="primary" FIELDS="id"/>
        <KEY NAME="name" TYPE="unique" FIELDS="name"/>
      </KEYS>
    </TABLE>
    <TABLE NAME="user">
      <FIELDS>
        <FIELD NAME="id" TYPE="int" LENGTH="10" NOTNULL="true" SEQUENCE="true"/>
        <FIELD NAME="deleted" TYPE="int" LENGTH="1" NOTNULL="true" DEFAULT="0" SEQUENCE="false"/>
      </FIELDS>
      <KEYS>
        <KEY NAME="primary" TYPE="primary" FIELDS="id"/>
      </KEYS>
    </TABLE>
    <TABLE NAME="course">
      <FIELDS>
        <FIELD NAME="id" TYPE="int" LENGTH="10" NOTNULL="true" SEQUENCE="true"/>
      </FIELDS>
      <KEYS>
        <KEY NAME="primary" TYPE="primary" FIELDS="id"/>
      </KEYS>
    </TABLE>
    <TABLE NAME="enrol">
      <FIELDS>
        <FIELD NAME="id" TYPE="int" LENGTH="10" NOTNULL="true" SEQUENCE="true"/>
        <FIELD NAME="status" TYPE="int" LENGTH="10" NOTNULL="true" DEFAULT="0" SEQUENCE="false"/>
        <FIELD NAME="courseid" TYPE="int" LENGTH="10" NOTNULL="true" SEQUENCE="false"/>
      </FIELDS>
      <KEYS>
        <KEY NAME="primary" TYPE="primary" FIELDS="id"/>
        <KEY NAME="courseid" TYPE="foreign" FIELDS="courseid" REFTABLE="course" REFFIELDS="id"/>
      </KEYS>
    </TABLE>
    <TABLE NAME="user_enrolments">
      <FIELDS>
        <FIELD NAME="id" TYPE="int" LENGTH="10" NOTNULL="true" SEQUENCE="true"/>
        <FIELD NAME="status" TYPE="int" LENGTH="10" NOTNULL="true" DEFAULT="0" SEQUENCE="false"/>
        <FIELD NAME="enrolid" TYPE="int" LENGTH="10" NOTNULL="true" SEQUENCE="false"/>
        <FIELD NAME="userid" TYPE="int" LENGTH="10" NOTNULL="true" SEQUENCE="false"/>
        <FIELD NAME="timestart" TYPE="int" LENGTH="10" NOTNULL="true" DEFAULT="0" SEQUENCE="false"/>
        <FIELD NAME="timeend" TYPE="int" LENGTH="10" NOTNULL="true" DEFAULT="2147483647" SEQUENCE="false"/>
        <FIELD NAME="modifierid" TYPE="int" LENGTH="10" NOTNULL="true" DEFAULT="0" SEQUENCE="false"/>
        <FIELD NAME="timecreated" TYPE="int" LENGTH="10" NOTNULL="true" DEFAULT="0" SEQUENCE="false"/>
        <FIELD NAME="timemodified" TYPE="int" LENGTH="10" NOTNULL="true" DEFAULT="0" SEQUENCE="false"/>
      </FIELDS>
      <KEYS>
        <KEY NAME="primary" TYPE="primary" FIELDS="id"/>
        <KEY NAME="enrolid" TYPE="foreign" FIELDS="enrolid" REFTABLE="enrol" REFFIELDS="id"/>
        <KEY NAME="userid" TYPE="foreign" FIELDS="userid" REFTABLE="user" REFFIELDS="id"/>
        <KEY NAME="modifierid" TYPE="foreign" FIELDS="modifierid" REFTABLE="user" REFFIELDS="id"/>
      </KEYS>
      <INDEXES>
        <INDEX NAME="enrolid-userid" UNIQUE="true" FIELDS="enrolid, userid"/>
      </INDEXES>
    </TABLE>
    <TABLE NAME="grade_probe">
      <FIELDS>
        <FIELD NAME="id" TYPE="int" LENGTH="10" NOTNULL="true" SEQUENCE="true"/>
        <FIELD NAME="itemtype" TYPE="char" LENGTH="30" NOTNULL="true" DEFAULT="manual" SEQUENCE="false"/>
        <FIELD NAME="note" TYPE="char" LENGTH="32" NOTNULL="false" SEQUENCE="false"/>
        <FIELD NAME="label" TYPE="char" LENGTH="16" NOTNULL="true" DEFAULT="it's" SEQUENCE="false"/>
        <FIELD NAME="grademax" TYPE="number" LENGTH="10" DECIMALS="5" NOTNULL="true" DEFAULT="100" SEQUENCE="false"/>
        <FIELD NAME="weight" TYPE="number" LENGTH="10" NOTNULL="true" DEFAULT="0" SEQUENCE="false"/>
        <FIELD NAME="sortorder" TYPE="int" LENGTH="10" NOTNULL="true" DEFAULT="-1" SEQUENCE="false"/>
      </FIELDS>
      <KEYS>
        <KEY NAME="primary" TYPE="primary" FIELDS="id"/>
      </KEYS>
    </TABLE>
  </TABLES>
</XMLDB>
"""


def make_pg_col(
    name: str,
    ordinal: int,
    formatted_type: str,
    not_null: bool = True,
    default: Any = None,
    identity: str = "",
) -> dict[str, Any]:
    return {
        "name": name,
        "ordinal": ordinal,
        "formatted_type": formatted_type,
        "not_null": not_null,
        "default": default,
        "identity": identity,
        "generated": "",
    }


def make_valid_pg_snapshot(prefix: str = "mdl_") -> dict[str, Any]:
    def seq_name(base: str) -> str:
        return f"{prefix}{base}_id_seq"

    def pk_con(base: str) -> dict[str, Any]:
        return {
            "name": f"{prefix}{base}_pk",
            "contype": "p",
            "definition": "PRIMARY KEY (id)",
        }

    def pk_idx(base: str) -> dict[str, Any]:
        return {
            "name": f"{prefix}{base}_pk",
            "is_primary": True,
            "is_unique": True,
            "definition": f"CREATE UNIQUE INDEX {prefix}{base}_pk ON public.{prefix}{base} USING btree (id)",
        }

    tables = [
        {
            "name": f"{prefix}config",
            "relkind": "r",
            "columns": [
                make_pg_col("id", 1, "bigint", True, f"nextval('{seq_name('config')}'::regclass)"),
                make_pg_col("name", 2, "character varying(255)", True, "''::character varying"),
                make_pg_col("value", 3, "text", True, None),
            ],
            "constraints": [pk_con("config")],
            "indexes": [
                pk_idx("config"),
                {
                    "name": f"{prefix}conf_nam_uix",
                    "is_primary": False,
                    "is_unique": True,
                    "definition": f"CREATE UNIQUE INDEX {prefix}conf_nam_uix ON public.{prefix}config USING btree (name)",
                },
            ],
            "triggers": [],
        },
        {
            "name": f"{prefix}user",
            "relkind": "r",
            "columns": [
                make_pg_col("id", 1, "bigint", True, f"nextval('{seq_name('user')}'::regclass)"),
                make_pg_col("deleted", 2, "smallint", True, "0"),
            ],
            "constraints": [pk_con("user")],
            "indexes": [pk_idx("user")],
            "triggers": [],
        },
        {
            "name": f"{prefix}course",
            "relkind": "r",
            "columns": [
                make_pg_col("id", 1, "bigint", True, f"nextval('{seq_name('course')}'::regclass)"),
            ],
            "constraints": [pk_con("course")],
            "indexes": [pk_idx("course")],
            "triggers": [],
        },
        {
            "name": f"{prefix}enrol",
            "relkind": "r",
            "columns": [
                make_pg_col("id", 1, "bigint", True, f"nextval('{seq_name('enrol')}'::regclass)"),
                make_pg_col("status", 2, "bigint", True, "'0'::bigint"),
                make_pg_col("courseid", 3, "bigint", True, None),
            ],
            "constraints": [pk_con("enrol")],
            "indexes": [pk_idx("enrol")],
            "triggers": [],
        },
        {
            "name": f"{prefix}user_enrolments",
            "relkind": "r",
            "columns": [
                make_pg_col("id", 1, "bigint", True, f"nextval('{seq_name('user_enrolments')}'::regclass)"),
                make_pg_col("status", 2, "bigint", True, "'0'::bigint"),
                make_pg_col("enrolid", 3, "bigint", True, None),
                make_pg_col("userid", 4, "bigint", True, None),
                make_pg_col("timestart", 5, "bigint", True, "0"),
                make_pg_col("timeend", 6, "bigint", True, "2147483647"),
                make_pg_col("modifierid", 7, "bigint", True, "'0'::bigint"),
                make_pg_col("timecreated", 8, "bigint", True, "0"),
                make_pg_col("timemodified", 9, "bigint", True, "0"),
            ],
            "constraints": [pk_con("user_enrolments")],
            "indexes": [
                pk_idx("user_enrolments"),
                {
                    "name": f"{prefix}userenro_enruse_uix",
                    "is_primary": False,
                    "is_unique": True,
                    "definition": f"CREATE UNIQUE INDEX {prefix}userenro_enruse_uix ON public.{prefix}user_enrolments USING btree (enrolid, userid)",
                },
            ],
            "triggers": [],
        },
        {
            "name": f"{prefix}grade_probe",
            "relkind": "r",
            "columns": [
                make_pg_col("id", 1, "bigint", True, f"nextval('public.{seq_name('grade_probe')}'::regclass)"),
                make_pg_col("itemtype", 2, "character varying(30)", True, "'manual'::character varying"),
                make_pg_col("note", 3, "character varying(32)", False, "NULL::character varying"),
                make_pg_col("label", 4, "character varying(16)", True, "'it''s'::character varying"),
                make_pg_col("grademax", 5, "numeric(10,5)", True, "'100.00000'::numeric"),
                make_pg_col("weight", 6, "numeric(10,0)", True, "0"),
                make_pg_col("sortorder", 7, "bigint", True, "(-1)::bigint"),
            ],
            "constraints": [pk_con("grade_probe")],
            "indexes": [pk_idx("grade_probe")],
            "triggers": [],
        },
    ]

    sequences = [
        {"name": seq_name(base), "data_type": "bigint", "start_value": 1, "min_value": 1, "max_value": 9223372036854775807, "increment_by": 1, "cycle": False}
        for base in ("config", "user", "course", "enrol", "user_enrolments", "grade_probe")
    ]

    return {
        "engine": "pgsql",
        "schema": "public",
        "tables": tables,
        "sequences": sequences,
        "views": [],
        "types": [],
    }


def build_valid_sqlite_db(db_path: Path, prefix: str = "mdl_", typed_dims: bool = False) -> None:
    char_config = "VARCHAR(255)" if typed_dims else "TEXT"
    char_itemtype = "VARCHAR(30)" if typed_dims else "TEXT"
    char_note = "VARCHAR(32)" if typed_dims else "TEXT"
    char_label = "VARCHAR(16)" if typed_dims else "TEXT"
    num_grademax = "NUMERIC(10, 5)" if typed_dims else "REAL"
    num_weight = "NUMERIC(10)" if typed_dims else "NUMERIC"

    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            f"""
            PRAGMA foreign_keys = ON;
            CREATE TABLE "{prefix}config" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name {char_config} NOT NULL DEFAULT '',
                value TEXT NOT NULL
            );
            CREATE UNIQUE INDEX "{prefix}conf_nam_uix" ON "{prefix}config" (name);

            CREATE TABLE "{prefix}user" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                deleted INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE "{prefix}course" (
                id INTEGER PRIMARY KEY
            );

            CREATE TABLE "{prefix}enrol" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                status INTEGER NOT NULL DEFAULT '0',
                courseid INTEGER NOT NULL,
                FOREIGN KEY (courseid) REFERENCES "{prefix}course" (id)
            );

            CREATE TABLE "{prefix}user_enrolments" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                status INTEGER NOT NULL DEFAULT 0,
                enrolid INTEGER NOT NULL,
                userid INTEGER NOT NULL,
                timestart INTEGER NOT NULL DEFAULT 0,
                timeend INTEGER NOT NULL DEFAULT 2147483647,
                modifierid INTEGER NOT NULL DEFAULT 0,
                timecreated INTEGER NOT NULL DEFAULT 0,
                timemodified INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (enrolid) REFERENCES "{prefix}enrol" (id),
                FOREIGN KEY (userid) REFERENCES "{prefix}user" (id),
                FOREIGN KEY (modifierid) REFERENCES "{prefix}user" (id),
                UNIQUE (enrolid, userid)
            );

            CREATE TABLE "{prefix}grade_probe" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                itemtype {char_itemtype} NOT NULL DEFAULT 'manual',
                note {char_note} DEFAULT NULL,
                label {char_label} NOT NULL DEFAULT 'it''s',
                grademax {num_grademax} NOT NULL DEFAULT 100.0,
                weight {num_weight} NOT NULL DEFAULT 0,
                sortorder INTEGER NOT NULL DEFAULT (-1)
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def find_table(snap: dict[str, Any], name: str) -> dict[str, Any]:
    for t in snap["tables"]:
        if t["name"] == name:
            return t
    raise KeyError(name)


def find_col(snap: dict[str, Any], table_name: str, col_name: str) -> dict[str, Any]:
    tbl = find_table(snap, table_name)
    for c in tbl["columns"]:
        if c["name"] == col_name:
            return c
    raise KeyError((table_name, col_name))


class TestCheckXmldbLiveCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_check_xmldb()
        cls.tmp = tempfile.TemporaryDirectory(prefix="test-check-xmldb-")
        cls.tmpdir = Path(cls.tmp.name)
        cls.xmldb_path = cls.tmpdir / "install.xml"
        cls.xmldb_path.write_text(XMLDB_FIXTURE, encoding="utf-8")
        cls.tables, _ = cls.mod.load_xmldb_sources(str(cls.xmldb_path))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def _verify_snap(self, snap: dict[str, Any], prefix: str = "mdl_", projection: Path | None = None) -> tuple[str, int]:
        snap_path = self.tmpdir / f"snap_{id(snap)}.json"
        snap_path.write_text(json.dumps(snap, indent=2), encoding="utf-8")
        return self.mod.verify_live_catalog(snap_path, self.tables, prefix, projection)

    def _assert_fails(self, snap: dict[str, Any], expected_substr: str, prefix: str = "mdl_") -> None:
        with self.assertRaises(SystemExit) as ctx:
            self._verify_snap(snap, prefix=prefix)
        msg = str(ctx.exception)
        self.assertIn(expected_substr, msg, f"Expected {expected_substr!r} in error message:\n{msg}")

    # ------------------------------------------------------------------
    # PostgreSQL positive tests
    # ------------------------------------------------------------------
    def test_pg_valid_full_snapshot_passes(self) -> None:
        snap = make_valid_pg_snapshot()
        engine, count = self._verify_snap(snap)
        self.assertEqual(engine, "pgsql")
        self.assertEqual(count, 6)

    def test_pg_valid_with_w1_projection_passes(self) -> None:
        snap = make_valid_pg_snapshot()
        engine, count = self._verify_snap(snap, projection=REPO_ROOT / "infra/moodle/w1.xml")
        self.assertEqual(engine, "pgsql")
        self.assertEqual(count, 5)

    def test_pg_identity_sequence_passes(self) -> None:
        snap = make_valid_pg_snapshot()
        col = find_col(snap, "mdl_course", "id")
        col["default"] = None
        col["identity"] = "d"
        snap["sequences"] = [s for s in snap["sequences"] if s["name"] != "mdl_course_id_seq"]
        engine, _ = self._verify_snap(snap)
        self.assertEqual(engine, "pgsql")

        col["identity"] = "a"
        engine, _ = self._verify_snap(snap)
        self.assertEqual(engine, "pgsql")

    # ------------------------------------------------------------------
    # PostgreSQL DEFAULT negative tests
    # ------------------------------------------------------------------
    def test_pg_default_wrong_int_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_user", "deleted")["default"] = "'1'::smallint"
        self._assert_fails(snap, "mdl_user.deleted: live DEFAULT mismatch")

    def test_pg_default_missing_int_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_user_enrolments", "timeend")["default"] = None
        self._assert_fails(snap, "mdl_user_enrolments.timeend: missing live DEFAULT")

    def test_pg_default_missing_notnull_char_empty_default_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_config", "name")["default"] = None
        self._assert_fails(snap, "mdl_config.name: missing live DEFAULT (expected '')")

    def test_pg_default_wrong_notnull_char_default_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_config", "name")["default"] = "'nonempty'::character varying"
        self._assert_fails(snap, "mdl_config.name: live DEFAULT mismatch")

    def test_pg_default_spurious_on_no_default_col_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_enrol", "courseid")["default"] = "'0'::bigint"
        self._assert_fails(snap, "mdl_enrol.courseid: unexpected live DEFAULT")

    def test_pg_default_wrong_number_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_grade_probe", "grademax")["default"] = "'50.00000'::numeric"
        self._assert_fails(snap, "mdl_grade_probe.grademax: live DEFAULT mismatch")

    def test_pg_default_cast_expression_counterexamples_rejected(self) -> None:
        cases = [
            ("'0'::bigint + 1", "0", "mdl_enrol", "status"),
            ("'0'::bigint IS NOT NULL", "0", "mdl_enrol", "status"),
            ("('0'::integer * 2)", "0", "mdl_enrol", "status"),
            ("'2147483647'::bigint - 10", "2147483647", "mdl_user_enrolments", "timeend"),
            ("'0'::bigint + '1'::bigint", "0", "mdl_enrol", "status"),
            ("('0'::bigint + 1)::bigint", "0", "mdl_enrol", "status"),
        ]
        for raw_expr, forbidden_val, tbl_name, col_name in cases:
            with self.subTest(expr=raw_expr):
                normalized = self.mod.normalize_live_default("pgsql", raw_expr)
                self.assertNotEqual(
                    normalized,
                    forbidden_val,
                    f"normalize_live_default('pgsql', {raw_expr!r}) must not collapse to {forbidden_val!r}",
                )
                snap = make_valid_pg_snapshot()
                find_col(snap, tbl_name, col_name)["default"] = raw_expr
                self._assert_fails(snap, f"{tbl_name}.{col_name}: live DEFAULT mismatch")

    def test_pg_default_valid_type_casts_normalized(self) -> None:
        cases = [
            ("'0'::bigint", "0"),
            ("'0'::integer", "0"),
            ("'0'::int8", "0"),
            ("'0'::smallint", "0"),
            ("''::character varying", ""),
            ("'abc'::character varying(255)", "abc"),
            ("'abc'::text", "abc"),
            ("'100'::numeric", "100"),
            ("'100.25'::numeric(10,2)", "100.25"),
            ("'1.5'::double precision", "1.5"),
            ("'1.5'::real", "1.5"),
            ("'false'::boolean", "false"),
            ("'\\x00'::bytea", "\\x00"),
            ("'2026-01-01 00:00:00'::timestamp without time zone", "2026-01-01 00:00:00"),
            ("'2026-01-01 00:00:00+00'::timestamp(6) with time zone", "2026-01-01 00:00:00+00"),
            ("'0'::pg_catalog.int8", "0"),
            ("(('0'::bigint)::integer)", "0"),
            ("(-1)::bigint", "-1"),
            ("'a::b'::character varying", "a::b"),
        ]
        for raw_expr, expected in cases:
            with self.subTest(expr=raw_expr):
                self.assertEqual(self.mod.normalize_live_default("pgsql", raw_expr), expected)

    # ------------------------------------------------------------------
    # PostgreSQL SEQUENCE negative tests
    # ------------------------------------------------------------------
    def test_pg_sequence_missing_default_and_identity_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_config", "id")["default"] = None
        self._assert_fails(snap, "mdl_config.id: expected PG SEQUENCE")

    def test_pg_sequence_missing_from_catalog_sequences_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        snap["sequences"] = [s for s in snap["sequences"] if s["name"] != "mdl_config_id_seq"]
        self._assert_fails(snap, "mdl_config.id: PG SEQUENCE nextval('mdl_config_id_seq') not found")

    def test_pg_sequence_non_nextval_default_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_config", "id")["default"] = "'1'::bigint"
        self._assert_fails(snap, "mdl_config.id: expected PG SEQUENCE")

    def test_pg_unexpected_sequence_on_non_sequence_col_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_enrol", "courseid")["identity"] = "d"
        self._assert_fails(snap, "mdl_enrol.courseid: unexpected PG sequence/identity")

    # ------------------------------------------------------------------
    # PostgreSQL LENGTH and DECIMALS negative tests
    # ------------------------------------------------------------------
    def test_pg_char_length_mismatch_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_config", "name")["formatted_type"] = "character varying(128)"
        self._assert_fails(snap, "mdl_config.name: PG char type 'character varying(128)' LENGTH mismatch (expected 255)")

    def test_pg_char_missing_length_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_config", "name")["formatted_type"] = "text"
        self._assert_fails(snap, "mdl_config.name: PG char type 'text' missing LENGTH(255)")

    def test_pg_number_length_mismatch_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_grade_probe", "grademax")["formatted_type"] = "numeric(8,5)"
        self._assert_fails(snap, "mdl_grade_probe.grademax: PG number type 'numeric(8,5)' LENGTH mismatch (expected 10, got 8)")

    def test_pg_number_decimals_mismatch_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_grade_probe", "grademax")["formatted_type"] = "numeric(10,2)"
        self._assert_fails(snap, "mdl_grade_probe.grademax: PG number type 'numeric(10,2)' DECIMALS mismatch (expected 5, got 2)")

    def test_pg_number_missing_decimals_when_expected_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_grade_probe", "grademax")["formatted_type"] = "numeric(10)"
        self._assert_fails(snap, "mdl_grade_probe.grademax: PG number type 'numeric(10)' DECIMALS mismatch (expected 5, got 0)")

    def test_pg_number_missing_precision_scale_fails(self) -> None:
        snap = make_valid_pg_snapshot()
        find_col(snap, "mdl_grade_probe", "grademax")["formatted_type"] = "numeric"
        self._assert_fails(snap, "mdl_grade_probe.grademax: PG number type 'numeric' missing precision/scale")

    # ------------------------------------------------------------------
    # SQLite positive tests (real sqlite3 DB -> snapshot_sqlite)
    # ------------------------------------------------------------------
    def test_sqlite_valid_untyped_text_real_passes(self) -> None:
        db_path = self.tmpdir / "valid_untyped.sqlite"
        build_valid_sqlite_db(db_path, typed_dims=False)
        snap = self.mod.snapshot_sqlite(db_path)
        engine, count = self._verify_snap(snap)
        self.assertEqual(engine, "sqlite")
        self.assertEqual(count, 6)

    def test_sqlite_valid_with_dimensions_passes(self) -> None:
        db_path = self.tmpdir / "valid_typed.sqlite"
        build_valid_sqlite_db(db_path, typed_dims=True)
        snap = self.mod.snapshot_sqlite(db_path)
        engine, count = self._verify_snap(snap)
        self.assertEqual(engine, "sqlite")
        self.assertEqual(count, 6)

    # ------------------------------------------------------------------
    # SQLite DEFAULT negative tests
    # ------------------------------------------------------------------
    def test_sqlite_default_wrong_int_fails(self) -> None:
        db_path = self.tmpdir / "sq_bad_dflt_int.sqlite"
        build_valid_sqlite_db(db_path)
        snap = self.mod.snapshot_sqlite(db_path)
        find_col(snap, "mdl_user", "deleted")["default"] = "1"
        self._assert_fails(snap, "mdl_user.deleted: live DEFAULT mismatch")

    def test_sqlite_default_missing_notnull_char_fails(self) -> None:
        db_path = self.tmpdir / "sq_missing_char_dflt.sqlite"
        build_valid_sqlite_db(db_path)
        snap = self.mod.snapshot_sqlite(db_path)
        find_col(snap, "mdl_config", "name")["default"] = None
        self._assert_fails(snap, "mdl_config.name: missing live DEFAULT (expected '')")

    def test_sqlite_default_wrong_notnull_char_fails(self) -> None:
        db_path = self.tmpdir / "sq_wrong_char_dflt.sqlite"
        build_valid_sqlite_db(db_path)
        snap = self.mod.snapshot_sqlite(db_path)
        find_col(snap, "mdl_config", "name")["default"] = "'abc'"
        self._assert_fails(snap, "mdl_config.name: live DEFAULT mismatch")

    def test_sqlite_default_spurious_fails(self) -> None:
        db_path = self.tmpdir / "sq_spurious_dflt.sqlite"
        build_valid_sqlite_db(db_path)
        snap = self.mod.snapshot_sqlite(db_path)
        find_col(snap, "mdl_enrol", "courseid")["default"] = "0"
        self._assert_fails(snap, "mdl_enrol.courseid: unexpected live DEFAULT")

    # ------------------------------------------------------------------
    # SQLite SEQUENCE negative tests
    # ------------------------------------------------------------------
    def test_sqlite_sequence_int_instead_of_integer_fails(self) -> None:
        db_path = self.tmpdir / "sq_int_pk.sqlite"
        build_valid_sqlite_db(db_path)
        conn = sqlite3.connect(db_path)
        try:
            conn.executescript(
                """
                DROP TABLE "mdl_course";
                CREATE TABLE "mdl_course" (
                    id INT PRIMARY KEY
                );
                """
            )
        finally:
            conn.close()
        snap = self.mod.snapshot_sqlite(db_path)
        self._assert_fails(snap, "mdl_course.id: SQLite SEQUENCE=true requires exact type INTEGER")

    def test_sqlite_sequence_missing_pk_fails(self) -> None:
        db_path = self.tmpdir / "sq_no_pk.sqlite"
        build_valid_sqlite_db(db_path)
        conn = sqlite3.connect(db_path)
        try:
            conn.executescript(
                """
                DROP TABLE "mdl_grade_probe";
                CREATE TABLE "mdl_grade_probe" (
                    id INTEGER NOT NULL,
                    itemtype TEXT NOT NULL DEFAULT 'manual',
                    note TEXT DEFAULT NULL,
                    label TEXT NOT NULL DEFAULT 'it''s',
                    grademax REAL NOT NULL DEFAULT 100.0,
                    weight NUMERIC NOT NULL DEFAULT 0,
                    sortorder INTEGER NOT NULL DEFAULT (-1)
                );
                """
            )
        finally:
            conn.close()
        snap = self.mod.snapshot_sqlite(db_path)
        self._assert_fails(snap, "mdl_grade_probe.id: SQLite SEQUENCE=true requires single-column PRIMARY KEY")

    def test_sqlite_sequence_composite_pk_fails(self) -> None:
        db_path = self.tmpdir / "sq_composite_pk.sqlite"
        build_valid_sqlite_db(db_path)
        conn = sqlite3.connect(db_path)
        try:
            conn.executescript(
                """
                DROP TABLE "mdl_grade_probe";
                CREATE TABLE "mdl_grade_probe" (
                    id INTEGER NOT NULL,
                    itemtype TEXT NOT NULL DEFAULT 'manual',
                    note TEXT DEFAULT NULL,
                    label TEXT NOT NULL DEFAULT 'it''s',
                    grademax REAL NOT NULL DEFAULT 100.0,
                    weight NUMERIC NOT NULL DEFAULT 0,
                    sortorder INTEGER NOT NULL DEFAULT (-1),
                    PRIMARY KEY (id, itemtype)
                );
                """
            )
        finally:
            conn.close()
        snap = self.mod.snapshot_sqlite(db_path)
        self._assert_fails(snap, "mdl_grade_probe.id: SQLite SEQUENCE=true requires single-column PRIMARY KEY")

    def test_sqlite_sequence_tampered_sql_without_pk_fails(self) -> None:
        db_path = self.tmpdir / "sq_tampered_sql.sqlite"
        build_valid_sqlite_db(db_path)
        snap = self.mod.snapshot_sqlite(db_path)
        find_table(snap, "mdl_course")["sql"] = 'CREATE TABLE "mdl_course" (id INTEGER NOT NULL)'
        self._assert_fails(snap, "mdl_course.id: SQLite sqlite_master.sql missing INTEGER PRIMARY KEY")

    def test_sqlite_sequence_without_rowid_fails(self) -> None:
        db_path = self.tmpdir / "sq_without_rowid.sqlite"
        build_valid_sqlite_db(db_path)
        conn = sqlite3.connect(db_path)
        try:
            conn.executescript(
                """
                DROP TABLE "mdl_course";
                CREATE TABLE "mdl_course" (
                    id INTEGER PRIMARY KEY
                ) WITHOUT ROWID;
                """
            )
        finally:
            conn.close()
        snap = self.mod.snapshot_sqlite(db_path)
        self._assert_fails(snap, "mdl_course.id: SQLite SEQUENCE=true incompatible with WITHOUT ROWID")

    def test_sqlite_unexpected_autoincrement_on_non_sequence_fails(self) -> None:
        db_path = self.tmpdir / "sq_unexpected_autoinc.sqlite"
        build_valid_sqlite_db(db_path)
        snap = self.mod.snapshot_sqlite(db_path)
        find_table(snap, "mdl_user")["sql"] = (
            'CREATE TABLE "mdl_user" ('
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "deleted INTEGER NOT NULL DEFAULT 0 AUTOINCREMENT)"
        )
        self._assert_fails(snap, "mdl_user.deleted: unexpected SQLite AUTOINCREMENT on SEQUENCE!=true column")

    # ------------------------------------------------------------------
    # SQLite LENGTH and DECIMALS negative tests (when type carries dims)
    # ------------------------------------------------------------------
    def test_sqlite_char_length_mismatch_fails(self) -> None:
        db_path = self.tmpdir / "sq_char_len.sqlite"
        build_valid_sqlite_db(db_path, typed_dims=True)
        snap = self.mod.snapshot_sqlite(db_path)
        find_col(snap, "mdl_config", "name")["formatted_type"] = "VARCHAR(64)"
        self._assert_fails(snap, "mdl_config.name: SQLite char type 'VARCHAR(64)' LENGTH mismatch (expected 255)")

    def test_sqlite_number_length_mismatch_fails(self) -> None:
        db_path = self.tmpdir / "sq_num_len.sqlite"
        build_valid_sqlite_db(db_path, typed_dims=True)
        snap = self.mod.snapshot_sqlite(db_path)
        find_col(snap, "mdl_grade_probe", "grademax")["formatted_type"] = "NUMERIC(8, 5)"
        self._assert_fails(snap, "mdl_grade_probe.grademax: SQLite number type 'NUMERIC(8, 5)' LENGTH mismatch (expected 10, got 8)")

    def test_sqlite_number_decimals_mismatch_fails(self) -> None:
        db_path = self.tmpdir / "sq_num_dec.sqlite"
        build_valid_sqlite_db(db_path, typed_dims=True)
        snap = self.mod.snapshot_sqlite(db_path)
        find_col(snap, "mdl_grade_probe", "grademax")["formatted_type"] = "NUMERIC(10, 2)"
        self._assert_fails(snap, "mdl_grade_probe.grademax: SQLite number type 'NUMERIC(10, 2)' DECIMALS mismatch (expected 5, got 2)")

    def test_sqlite_number_missing_decimals_when_dim_present_fails(self) -> None:
        db_path = self.tmpdir / "sq_num_no_dec.sqlite"
        build_valid_sqlite_db(db_path, typed_dims=True)
        snap = self.mod.snapshot_sqlite(db_path)
        find_col(snap, "mdl_grade_probe", "grademax")["formatted_type"] = "NUMERIC(10)"
        self._assert_fails(snap, "mdl_grade_probe.grademax: SQLite number type 'NUMERIC(10)' DECIMALS mismatch (expected 5, got 0)")

    # ------------------------------------------------------------------
    # End-to-end CLI smoke test
    # ------------------------------------------------------------------
    def test_cli_end_to_end_sqlite_positive_and_negative(self) -> None:
        db_path = self.tmpdir / "cli.sqlite"
        snap_path = self.tmpdir / "cli_snap.json"
        build_valid_sqlite_db(db_path, typed_dims=True)

        res = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--snapshot-sqlite",
                str(db_path),
                "--output",
                str(snap_path),
                "--xmldb",
                str(self.xmldb_path),
                "--verify-live-catalog",
                str(snap_path),
                "--prefix",
                "mdl_",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, f"CLI positive failed:\nstdout={res.stdout}\nstderr={res.stderr}")
        self.assertIn("PASS live-catalog vs XMLDB (sqlite, prefix='mdl_'): 6 tables verified", res.stdout)

        bad_snap = copy.deepcopy(json.loads(snap_path.read_text(encoding="utf-8")))
        find_col(bad_snap, "mdl_config", "name")["default"] = None
        bad_snap_path = self.tmpdir / "cli_bad_snap.json"
        bad_snap_path.write_text(json.dumps(bad_snap, indent=2), encoding="utf-8")

        res_bad = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--xmldb",
                str(self.xmldb_path),
                "--verify-live-catalog",
                str(bad_snap_path),
                "--prefix",
                "mdl_",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(res_bad.returncode, 0, "CLI negative unexpectedly passed")
        self.assertIn("mdl_config.name: missing live DEFAULT", res_bad.stderr)


if __name__ == "__main__":
    unittest.main()
