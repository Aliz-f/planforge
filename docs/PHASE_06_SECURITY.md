# Phase 06.2 — Integration and security coverage review

Scope: single trusted local operator, untrusted requests, retrieval and model output. No public/multi-tenant authentication, OS sandbox or comprehensive pentest claim. Reviewed exact baseline source boundaries and existing test inventories, reused actual Phase 05 CI; no new local execution. Synthetic gateway tests exercise the native SDK and application controls, not actual LLM resistance. No testing against campus infrastructure beyond owner-authorized normal inference.

| Boundary | Existing exact test / evidence | Expected assertion |
|---|---|---|
| Native provenance | test_orchestration.test_rejects_candidate_without_native_calls; test_rejects_missing_validation; test_forged_reference_rejected | No forged completion |
| Injection/RAG | test_rag_integration.test_injection_remains_data_and_forged_source_rejected; test_existing_but_unretrieved_id_rejected; test_direct_middleware_requires_exact_callback_receipt | Untrusted content cannot grant provenance |
| Secret boundary | test_safety.test_literal_and_json_escaped_credential; test_journal_capture.test_rejected_review_redacts_secret_even_in_native_result; test_projection_excludes_reasoning_and_raw_fields | No configured secret/hidden reasoning in exports |
| Consent | test_project_save.test_declined_consent_never_dispatches_write; test_forged_complete_result_has_no_native_acceptance; test_mutated_result_cannot_authorize_save | No unauthorized save |
| MCP scope | test_mcp_stdio.test_real_discovery_read_scope_and_default_denials; test_server_enforces_scope_independent_of_host_adapter; test_reopened_grant_cannot_replay_same_run | Scoped access, no replay |
| Conflict | test_project_save.test_conflict_and_no_replay; test_mcp_stdio.test_stale_grant_consumed_after_conflict | No stale overwrite |
| Journal completeness | test_journal_capture.test_native_four_agent_messages_tool_io_and_exact_review_alias; test_complete_token_usage_once_per_chat_turn; test_partial_usage_is_not_fabricated | Actual observed records, unknown usage stays unknown |
| Retention and export | test_journal.test_retention_and_delete_protect_active; test_age_retention_and_cascade; test_journal_capture.test_cli_replay_without_provider_and_linked_clarifications | Bounded local records, no replay |
| Timeout/no progress | test_orchestration.test_wall_timeout; test_repeated_premature_calls_stop_without_progress; test_model_turn_budget_shared_across_native_agents | Bounded exit |
| Retry | test_provider_transport.test_no_retry_auth_schema_quota_or_provider_opt_out; test_no_retry_partial_response_connection_failure; test_auto_recovery.test_unsafe_and_semantic_review_not_retried | Classified bounded retry |
| Cancel/concurrency | test_run_manager.test_fifo_duplicate_queue_cap_and_queued_cancellation; test_running_cancel_cannot_accept_late_result; test_workspace_lock_refuses_second_owner_without_recovery | No duplicate or late success |
| Restart | test_run_manager.test_recovery_only_owned_managed_records_no_replay; test_project_save.test_lost_reply_and_cancel_after_real_commit_are_reconciled_without_replay; Docker CI 48691427341 | No duplicate/replayed writes |
| HTTP | test_web_api.test_security_and_safe_validation; test_bridge_headers_do_not_grant_local_authority; test_invalid_unicode_and_core_clarification_limits | Deny untrusted host/origin/CSRF, malformed JSON |
| Streaming admission | New test_phase06_http_boundary.py | Fragmented size limit, disconnect and ambiguous security headers before app dispatch |
| UI | test_web_api.test_submission_idempotency_exact_history_stream_and_export; frontend actual HTTP/Chromium CI 48691427467; WEB.5 owner acceptance | No duplicate admission, exact cursor/export |
| Persistence | #119 owner readback 5/19/35; Docker CI 48691427341 | Immutable history; no historical authority |
| Supply chain | dependency CI 48691427334; scripts/audit_repository.py | Configured policy, lock/packaging consistency |

Review: LocalSecurity performs exact Host/Origin checks and constant-time CSRF comparison, bounded accumulated body, strict JSON and response security headers. Existing HTTP tests assert invalid one-piece body, forged forwarding headers, malformed numbers/Unicode and no runner dispatch. Added direct ASGI boundary regressions for fragmented bodies, disconnect and duplicate security headers, exercising the real middleware without external network. No production code change; no confirmed runtime defect from this limited review. Existing deterministic credential detector explicitly covers configured literal/JSON escaped values, not all unknown sensitive data. Local loopback assumes trusted machine/operator; no public hosting. Existing RAG and MCP assertions prove application authority boundaries, not that every injection will be semantically resisted. Human reference review of generated security plans remains 06.4.

Exact candidate gate: full Python suite, compile, audit, OpenAPI and lock checks, frontend/Chromium, Docker and advisory workflows. Previous exact main passed, candidate results pending. Do not waive failed checks. Any new confirmed blocking defect gets focused reproduction, regression and scoped fix. No destructive tests on demo volume or seed. No independent scanner or exhaustive source audit conducted.


Phase 06.5 reconciliation: exact f63e0c3 all four workflows passed; 66a12a2 Python 530/530 (80.511s), frontend/advisory success, Docker pending at check. Actual first E02 journal verified post-header 45s timeout, no replay, null aggregate token usage and complete capture. See PHASE_06_METRICS.md for unresolved semantic/live criteria and remediation; not a comprehensive security audit.
