"""Validate a proposed decision surface, not actual host rendering or human consent.

Ephemeral projection only: no project writes, durable identifiers or gate transitions.
A host must separately observe native rendering and explicit submission.
"""

def text(value):
    return isinstance(value, str) and bool(value.strip())

def check_surface(surface, project, root, expected_action=None):
    if not isinstance(surface, dict):
        return ['DECISION_SURFACE_MISSING']
    issues = []
    def require(ok, code):
        if not ok:
            issues.append(code)
    require(text(project) and text(root) and surface.get('project_id') == project
            and surface.get('root_id') == root, 'DECISION_SURFACE_SCOPE_MISMATCH')
    require(text(surface.get('action_code')) and
            (expected_action is None or surface.get('action_code') == expected_action),
            'DECISION_SURFACE_ACTION_MISMATCH')
    require(text(surface.get('question')) and text(surface.get('context_reference')),
            'DECISION_CONTEXT_MISSING')
    options = surface.get('options')
    valid = isinstance(options, list) and len(options) == 4 and all(isinstance(x, dict) for x in options)
    require(valid and [x.get('id') for x in options] == ['A','B','C','D'],
            'DECISION_OPTIONS_INCOMPLETE')
    if valid:
        require(all(text(x.get('label')) for x in options) and
                len({x['label'].strip().casefold() for x in options if text(x.get('label'))}) == 4,
                'DECISION_OPTIONS_NOT_DISTINCT')
        require(all(all(text(x.get(k)) for k in ('pros','cons','next_action')) for x in options[:3]),
                'DECISION_TRADEOFFS_MISSING')
    require(surface.get('recommended') in ('A','B','C') and text(surface.get('recommendation_reason')),
            'DECISION_RECOMMENDATION_MISSING')
    require(surface.get('initial_selection') is None and 'initial_selection' in surface
            and surface.get('auto_submit') is False and surface.get('gate_approval') is False,
            'DECISION_CONSENT_UNSAFE')
    mode = surface.get('mode')
    if mode == 'NATIVE':
        require(all(surface.get(k) is True for k in ('single_select','d_editable','d_always_visible',
                    'd_typing_selects_d','explicit_submit','submit_disabled_until_valid')),
                'NATIVE_DECISION_CONTROL_SPEC_MISSING')
    elif mode == 'PLAIN_CHAT':
        require(text(surface.get('native_limitation')) and surface.get('d_free_text') is True
                and surface.get('explicit_chat_submission') is True, 'DECISION_FALLBACK_INCOMPLETE')
    else:
        require(False, 'DECISION_PRESENTATION_MODE_UNKNOWN')
    return sorted(set(issues))

def interaction_issues(state):
    """Infer obligation from known router output and stopping reason, not prose."""
    issues = []
    brief = state.get('resume_brief')
    if brief is not None and not isinstance(brief, dict):
        return ['RESUME_INTERACTION_PROJECTION_INVALID']
    brief = brief or {}
    step = brief.get('next_step', {})
    if not isinstance(step, dict):
        return ['RESUME_INTERACTION_PROJECTION_INVALID']
    if brief and brief.get('status') not in ('HUMAN_DECISION_REQUIRED','TECHNICAL_PREPARATION_CANDIDATE',
            'READ_ONLY_GUIDANCE','RECONCILIATION_REQUIRED'):
        issues.append('RESUME_INTERACTION_PROJECTION_INVALID')
    route_pending = brief.get('status') == 'HUMAN_DECISION_REQUIRED'
    reason = state.get('pause_reason')
    pending = state.get('pending_scientific_decision') is True or route_pending or reason in ('scientific_choice','gate_review')
    if pending and (state.get('show_continue') or state.get('plain_continue')):
        issues.append('INVALID_CONTINUE')
    if route_pending and state.get('pending_scientific_decision') is False:
        issues.append('PENDING_DECISION_CONTRADICTS_RESUME')
    # Identity/access/reconciliation blockers precede substantive choice. No invented menu.
    blocked = reason in ('blocked','material_conflict','permission_boundary','cost_boundary') or brief.get('status') == 'RECONCILIATION_REQUIRED'
    if blocked and (state.get('stopping') or state.get('round_finished') or brief.get('status') == 'RECONCILIATION_REQUIRED'):
        recovery = state.get('recovery_action')
        if not (isinstance(recovery, dict) and text(recovery.get('blocker'))
                and text(recovery.get('action')) and text(recovery.get('verification_criterion'))):
            issues.append('ACTIONABLE_RECOVERY_MISSING')
    elif pending:
        issues.extend(check_surface(state.get('decision_surface'), state.get('project_id'),
                                    state.get('root_id'), step.get('code')))
    # A declared substantive method activity cannot escape lookup by omitting trigger.
    method_route_action = step.get('code') in ('RESEARCHER_CHOOSE_AND_JUSTIFY_METHOD_ROUTE',
                                               'RESEARCHER_REVIEW_NEXT_METHOD_FIELD')
    if method_route_action and not blocked and not text(state.get('methodology_trigger')):
        issues.append('METHODOLOGY_TRIGGER_REQUIRED_FOR_ACTIVITY')
    activity = state.get('method_activity')
    if activity is not None:
        if activity not in ('NEW_METHOD','DESIGN_CHANGE','METHOD_REVIEW','ROUTINE','INFORMATIONAL'):
            issues.append('METHOD_ACTIVITY_INVALID')
        elif activity in ('NEW_METHOD','DESIGN_CHANGE','METHOD_REVIEW') and not text(state.get('methodology_trigger')):
            issues.append('METHODOLOGY_TRIGGER_REQUIRED_FOR_ACTIVITY')
    return sorted(set(issues))
