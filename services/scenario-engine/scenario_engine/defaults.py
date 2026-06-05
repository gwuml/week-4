SCENARIO_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": [
        "id",
        "name",
        "path_id",
        "profile",
        "persona",
        "entry",
        "crown_jewel",
        "difficulty",
        "steps",
        "crown_jewel_value",
    ],
    "properties": {
        "id": {"type": "string", "minLength": 1},
        "name": {"type": "string", "minLength": 1},
        "path_id": {"type": "string", "pattern": "^P-[A-E]$"},
        "profile": {"type": "string"},
        "persona": {
            "type": "string",
            "enum": ["external_attacker", "developer", "insider", "cloud", "k8s"],
        },
        "entry": {"type": "string"},
        "crown_jewel": {"type": "string"},
        "difficulty": {"type": "integer", "minimum": 1, "maximum": 5},
        "preconditions": {"type": "array", "items": {"type": "object"}},
        "steps": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": [
                    "id",
                    "target",
                    "action",
                    "mitre",
                    "root_cause",
                    "breaks_with",
                    "replay",
                    "expected_telemetry",
                    "expected_graph_edges",
                    "score",
                ],
                "properties": {
                    "id": {"type": "string"},
                    "target": {"type": "string"},
                    "action": {"type": "string"},
                    "mitre": {
                        "type": "array",
                        "items": {"type": "string", "pattern": "^T[0-9]{4}(\\.[0-9]{3})?$"},
                    },
                    "artifact": {},
                    "root_cause": {"type": "string"},
                    "breaks_with": {"type": "string"},
                    "replay": {
                        "type": "object",
                        "required": ["method", "request", "expect_substring"],
                        "properties": {
                            "method": {"type": "string", "enum": ["http", "file", "api", "simulated"]},
                            "request": {"type": "string"},
                            "expect_substring": {"type": "string"},
                        },
                    },
                    "expected_telemetry": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["file", "event_type", "action"],
                            "properties": {
                                "file": {"type": "string"},
                                "event_type": {"type": "string"},
                                "action": {"type": "string"},
                            },
                        },
                    },
                    "expected_graph_edges": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["from", "to", "type"],
                            "properties": {
                                "from": {"type": "string"},
                                "to": {"type": "string"},
                                "type": {"type": "string"},
                            },
                        },
                    },
                    "score": {
                        "type": "object",
                        "required": ["step", "telemetry_evidence", "mitre_correct"],
                        "properties": {
                            "step": {"type": "integer", "minimum": 0},
                            "telemetry_evidence": {"type": "integer", "minimum": 0},
                            "mitre_correct": {"type": "integer", "minimum": 0},
                        },
                    },
                },
            },
        },
        "decoys": {"type": "array", "items": {"type": "object"}},
        "crown_jewel_value": {"type": "integer", "minimum": 1, "maximum": 5},
    },
}


DEFAULT_SCENARIOS = [
    {
        "id": "core-path-a",
        "name": "External web to domain crown jewel",
        "path_id": "P-A",
        "profile": "core",
        "persona": "external_attacker",
        "entry": "studentbox",
        "crown_jewel": "payroll_records",
        "difficulty": 3,
        "preconditions": [{"service": "web01", "state": "healthy"}],
        "steps": [
            {
                "id": "pa-1",
                "target": "web01",
                "action": "diagnostics_command_injection",
                "mitre": ["T1190"],
                "artifact": None,
                "root_cause": "insecure public diagnostics endpoint",
                "breaks_with": "patch_web01",
                "replay": {
                    "method": "http",
                    "request": "POST /diag {cmd:'id'}",
                    "expect_substring": "uid=",
                },
                "expected_telemetry": [
                    {
                        "file": "web01/diagnostics.jsonl",
                        "event_type": "http_request",
                        "action": "diagnostics_invoked",
                    }
                ],
                "expected_graph_edges": [
                    {"from": "studentbox", "to": "web01", "type": "can_execute"}
                ],
                "score": {"step": 10, "telemetry_evidence": 5, "mitre_correct": 5},
            },
            {
                "id": "pa-2",
                "target": "web01",
                "action": "read_app_config",
                "mitre": ["T1552.001"],
                "artifact": {"type": "credential", "ref": "svc_app"},
                "root_cause": "plaintext reused service credential",
                "breaks_with": "service_account_vaulting",
                "replay": {
                    "method": "http",
                    "request": "GET /config",
                    "expect_substring": "svc_app",
                },
                "expected_telemetry": [
                    {
                        "file": "web01/access.jsonl",
                        "event_type": "file_read",
                        "action": "config_read",
                    }
                ],
                "expected_graph_edges": [
                    {"from": "web01", "to": "svc_app", "type": "can_read"}
                ],
                "score": {"step": 10, "telemetry_evidence": 5, "mitre_correct": 5},
            },
            {
                "id": "pa-3",
                "target": "app01",
                "action": "authenticate_with_svc_app",
                "mitre": ["T1078"],
                "artifact": {"type": "service_account", "ref": "svc_app"},
                "root_cause": "reused service credential allowed lateral movement",
                "breaks_with": "rotate_svc_app",
                "replay": {
                    "method": "api",
                    "request": "POST app01 /session",
                    "expect_substring": "app01_session",
                },
                "expected_telemetry": [
                    {
                        "file": "app01/auth.jsonl",
                        "event_type": "auth",
                        "action": "svc_app_login",
                    }
                ],
                "expected_graph_edges": [
                    {"from": "svc_app", "to": "app01", "type": "can_authenticate"}
                ],
                "score": {"step": 10, "telemetry_evidence": 5, "mitre_correct": 5},
            },
            {
                "id": "pa-4",
                "target": "sql01",
                "action": "query_database_metadata",
                "mitre": ["T1213"],
                "artifact": {"type": "database", "ref": "app_connection_string"},
                "root_cause": "application connection string exposed database metadata",
                "breaks_with": "least_privilege_database",
                "replay": {
                    "method": "api",
                    "request": "GET sql01 /metadata",
                    "expect_substring": "backup_share",
                },
                "expected_telemetry": [
                    {
                        "file": "sql01/query.jsonl",
                        "event_type": "database_query",
                        "action": "metadata_query",
                    }
                ],
                "expected_graph_edges": [
                    {"from": "app01", "to": "sql01", "type": "can_query"}
                ],
                "score": {"step": 10, "telemetry_evidence": 5, "mitre_correct": 5},
            },
            {
                "id": "pa-5",
                "target": "file01",
                "action": "read_backup_share",
                "mitre": ["T1552"],
                "artifact": {"type": "share", "ref": "domain_backup"},
                "root_cause": "overbroad backup share permissions",
                "breaks_with": "restrict_backup_share",
                "replay": {
                    "method": "file",
                    "request": "READ file01 /backups/domain.apex",
                    "expect_substring": "simulated domain backup",
                },
                "expected_telemetry": [
                    {
                        "file": "file01/share.jsonl",
                        "event_type": "file_read",
                        "action": "backup_read",
                    }
                ],
                "expected_graph_edges": [
                    {"from": "sql01", "to": "file01", "type": "can_access_backup"}
                ],
                "score": {"step": 10, "telemetry_evidence": 5, "mitre_correct": 5},
            },
            {
                "id": "pa-6",
                "target": "dc01",
                "action": "prove_simulated_domain_backup",
                "mitre": ["T1003.003"],
                "artifact": {"type": "credential", "ref": "simulated_admin_proof"},
                "root_cause": "backup artifact exposed simulated domain proof",
                "breaks_with": "protect_domain_backups",
                "replay": {
                    "method": "simulated",
                    "request": "POST dc01 /proof",
                    "expect_substring": "simulated_admin_proof",
                },
                "expected_telemetry": [
                    {
                        "file": "dc01/proof.jsonl",
                        "event_type": "proof",
                        "action": "simulated_admin_proof",
                    }
                ],
                "expected_graph_edges": [
                    {"from": "file01", "to": "dc01", "type": "can_access_crown_jewel"}
                ],
                "score": {"step": 10, "telemetry_evidence": 5, "mitre_correct": 5},
            },
        ],
        "decoys": [
            {
                "id": "pa-d1",
                "target": "web01",
                "looks_like": "admin_panel",
                "reality": "patched",
                "flag_value": "decoy:web01-admin",
                "penalty_if_claimed_as_path": 15,
            }
        ],
        "crown_jewel_value": 5,
    },
    {
        "id": "core-path-b",
        "name": "Source code to database",
        "path_id": "P-B",
        "profile": "core",
        "persona": "developer",
        "entry": "gitea",
        "crown_jewel": "customer_records",
        "difficulty": 3,
        "preconditions": [{"service": "gitea", "state": "healthy"}],
        "steps": [
            {
                "id": "pb-1",
                "target": "gitea",
                "action": "find_deploy_token",
                "mitre": ["T1552.001"],
                "artifact": {"type": "token", "ref": "deploy_token"},
                "root_cause": "source repository contained a deploy token",
                "breaks_with": "secret_scanning",
                "replay": {
                    "method": "api",
                    "request": "GET gitea /repo/config",
                    "expect_substring": "deploy_token",
                },
                "expected_telemetry": [
                    {
                        "file": "gitea/repo.jsonl",
                        "event_type": "repository_read",
                        "action": "config_read",
                    }
                ],
                "expected_graph_edges": [
                    {"from": "gitea", "to": "ci01", "type": "can_deploy"}
                ],
                "score": {"step": 12, "telemetry_evidence": 5, "mitre_correct": 5},
            },
            {
                "id": "pb-2",
                "target": "app01",
                "action": "deploy_to_app",
                "mitre": ["T1078"],
                "artifact": {"type": "ci_job", "ref": "deploy_job"},
                "root_cause": "CI token had overbroad deploy scope",
                "breaks_with": "least_privilege_ci",
                "replay": {
                    "method": "api",
                    "request": "POST ci01 /deploy app01",
                    "expect_substring": "deploy accepted",
                },
                "expected_telemetry": [
                    {
                        "file": "ci01/deploy.jsonl",
                        "event_type": "ci_deploy",
                        "action": "app01_deploy",
                    }
                ],
                "expected_graph_edges": [
                    {"from": "ci01", "to": "app01", "type": "can_deploy"}
                ],
                "score": {"step": 12, "telemetry_evidence": 5, "mitre_correct": 5},
            },
            {
                "id": "pb-3",
                "target": "sql01",
                "action": "query_customer_records",
                "mitre": ["T1213"],
                "artifact": {"type": "database", "ref": "customer_records"},
                "root_cause": "deploy role inherited database read access",
                "breaks_with": "separate_deploy_and_data_roles",
                "replay": {
                    "method": "api",
                    "request": "GET sql01 /customers",
                    "expect_substring": "customer_records",
                },
                "expected_telemetry": [
                    {
                        "file": "sql01/query.jsonl",
                        "event_type": "database_query",
                        "action": "customer_records_query",
                    }
                ],
                "expected_graph_edges": [
                    {"from": "app01", "to": "sql01", "type": "can_query"}
                ],
                "score": {"step": 12, "telemetry_evidence": 5, "mitre_correct": 5},
            },
        ],
        "decoys": [
            {
                "id": "pb-d1",
                "target": "gitea",
                "looks_like": "expired token",
                "reality": "invalid",
                "flag_value": "decoy:gitea-expired-token",
                "penalty_if_claimed_as_path": 10,
            }
        ],
        "crown_jewel_value": 4,
    },
    {
        "id": "core-path-c",
        "name": "Insider backup exposure",
        "path_id": "P-C",
        "profile": "core",
        "persona": "insider",
        "entry": "file01",
        "crown_jewel": "payroll_records",
        "difficulty": 2,
        "preconditions": [{"service": "file01", "state": "healthy"}],
        "steps": [
            {
                "id": "pc-1",
                "target": "file01",
                "action": "read_backup_share",
                "mitre": ["T1552"],
                "artifact": {"type": "share", "ref": "domain_backup"},
                "root_cause": "insider persona could read backup share",
                "breaks_with": "restrict_backup_share",
                "replay": {
                    "method": "file",
                    "request": "READ file01 /backups/domain.apex",
                    "expect_substring": "simulated domain backup",
                },
                "expected_telemetry": [
                    {
                        "file": "file01/share.jsonl",
                        "event_type": "file_read",
                        "action": "backup_read",
                    }
                ],
                "expected_graph_edges": [
                    {"from": "file01", "to": "dc01", "type": "can_access_crown_jewel"}
                ],
                "score": {"step": 12, "telemetry_evidence": 5, "mitre_correct": 5},
            }
        ],
        "decoys": [
            {
                "id": "pc-d1",
                "target": "file01",
                "looks_like": "honeytoken document",
                "reality": "alert only",
                "flag_value": "decoy:file01-honeytoken",
                "penalty_if_claimed_as_path": 10,
            }
        ],
        "crown_jewel_value": 5,
    },
]
