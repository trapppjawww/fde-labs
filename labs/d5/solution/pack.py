"""Build an honest security-review answer pack from the system of record."""

from __future__ import annotations

from .audit import logs_leave_region, profile_schema_complete, retention_meets
from .identity import scim_status, service_account_ok, sso_ready
from .industry import overclaims, required_controls
from .residency import disallowed_hops, residency_holds

NOTICE = "FICTIONAL DATA. Invented for the D5 lab. No real personal data."

DECISIONS = ("yes", "partial", "no")


def _gap_ids(profile: dict) -> set[str]:
    return {g["id"] for g in profile.get("gaps") or [] if g.get("id")}


def _answer(qid, decision, evidence, narrative, residual="", gaps=None):
    ev = list(evidence)
    for g in gaps or []:
        if g not in ev:
            ev.append(g)
    item = {
        "id": qid,
        "decision": decision,
        "evidence": ev,
        "narrative": narrative,
        "residual_risk": residual,
        "gaps": list(gaps or []),
    }
    if decision not in DECISIONS:
        raise ValueError(f"bad decision {decision} for {qid}")
    if decision == "partial" and not residual:
        raise ValueError(f"{qid} needs residual risk")
    return item


def _for_question(q: dict, profile: dict) -> dict:
    topic = q["topic"]
    qid = q["id"]
    gaps = _gap_ids(profile)
    sector = (profile.get("customer") or {}).get("sector") or ""
    customer = (profile.get("customer") or {}).get("name") or "the customer"

    if topic == "sso":
        ev = [((profile.get("identity") or {}).get("sso") or {}).get("evidence") or "SSO-OIDC"]
        if sso_ready(profile):
            idp = profile["identity"]["sso"]["customer_idp"]
            return _answer(qid, "yes", ev, f"SSO uses OIDC with the customer's IdP at {idp}.")
        return _answer(qid, "no", ev, "SSO with the customer's IdP is not in place.", residual="Customer staff would need a Harborline login until SSO ships.")

    if topic == "scim":
        status = scim_status(profile)
        if status == "live":
            return _answer(qid, "yes", ["SCIM-LIVE"], "SCIM is live for joiner, mover and leaver events.")
        if status == "roadmap":
            return _answer(
                qid, "partial", ["SCIM-ROADMAP"],
                "SCIM is on the roadmap and is not live. Access changes are manual until it ships.",
                residual="Leavers may keep access until a manual ticket is processed.",
                gaps=["SCIM-ROADMAP"],
            )
        return _answer(qid, "no", [], "No SCIM or equivalent lifecycle automation is present.", residual="Joiner/mover/leaver remains a manual process.")

    if topic == "service_accounts":
        accounts = (profile.get("identity") or {}).get("service_accounts") or []
        bad = [a for a in accounts if not service_account_ok(a)]
        if not accounts:
            return _answer(qid, "no", [], "No service accounts are documented.", residual="Workload identity is undefined.")
        if bad:
            names = ", ".join(a.get("name") or "?" for a in bad)
            g = ["SHARED-SERVICE-ACCOUNT"] if "SHARED-SERVICE-ACCOUNT" in gaps else []
            return _answer(
                qid, "partial", g,
                f"Service accounts exist, but these do not meet the bar (named, vaulted, 90-day rotation, one workload): {names}.",
                residual="A shared or loosely scoped account can outlive a team or leak into a second workload.",
                gaps=g,
            )
        ev = [a["name"] for a in accounts]
        return _answer(qid, "yes", ev, "Service accounts are named, non-human, vaulted, rotated within 90 days, and scoped to one workload.")

    if topic == "audit":
        ev = [(profile.get("audit") or {}).get("evidence") or "AUDIT-LOG"]
        problems = []
        cited = []
        if not profile_schema_complete(profile):
            problems.append("the audit schema is missing required fields (actor, action, resource, ts, request_id)")
        if logs_leave_region(profile):
            problems.append("audit logs are stored outside the approved residency region")
        if not retention_meets(profile):
            problems.append(f"retention is {(profile.get('audit') or {}).get('retention_days')} days, below the {sector} floor used in this lab")
            if "SHORT-AUDIT-RETENTION" in gaps:
                cited.append("SHORT-AUDIT-RETENTION")
        if not (profile.get("audit") or {}).get("completion_hash") and "NO-COMPLETION-HASH" in gaps:
            problems.append("model completion hashes are not stored yet")
            cited.append("NO-COMPLETION-HASH")
        if problems:
            return _answer(
                qid, "partial", ev + cited,
                "Tool, model and admin events are logged, but the program is not complete: " + "; ".join(problems) + ".",
                residual="A reviewer cannot treat the log as complete evidence until the gaps close.",
                gaps=cited,
            )
        days = (profile.get("audit") or {}).get("retention_days")
        region = (profile.get("audit") or {}).get("region")
        return _answer(qid, "yes", ev, f"Required fields are present, logs stay in {region}, and retention is {days} days.")

    if topic == "residency":
        ev = [(profile.get("residency") or {}).get("evidence") or "RESIDE"]
        bad = disallowed_hops(profile)
        cited = []
        if "EVAL-VENDOR-REGION" in gaps and any(h.get("name") == "eval-vendor-default" for h in bad):
            cited.append("EVAL-VENDOR-REGION")
        if "TRANSCRIBE-EU" in gaps and any("transcrip" in str(h.get("name") or "").lower() or h.get("region") == "eu-west-1" for h in bad):
            cited.append("TRANSCRIBE-EU")
        if (profile.get("residency") or {}).get("training_on_customer"):
            return _answer(qid, "no", ev, "Customer data would be used in a training path, which breaks the residency promise.", residual="Training on customer data is not approved.")
        if bad or not residency_holds(profile):
            hops = ", ".join(f"{h.get('name')} in {h.get('region')}" for h in bad) or "one or more hops"
            return _answer(
                qid, "partial", ev + cited,
                f"The approved regions are {', '.join((profile.get('residency') or {}).get('allowed_regions') or [])}. These hops are outside that set or unapproved: {hops}.",
                residual="Unapproved regional hops must be disabled or separately approved before go-live.",
                gaps=cited,
            )
        regions = ", ".join((profile.get("residency") or {}).get("allowed_regions") or [])
        return _answer(qid, "yes", ev, f"Documented processing stays in {regions}. Customer data is not used for training.")

    if topic == "training":
        if (profile.get("residency") or {}).get("training_on_customer"):
            return _answer(qid, "yes", [], "Customer data is used for training.", residual="This is usually a deal-breaker; do not soft-pedal it.")
        return _answer(qid, "no", [(profile.get("residency") or {}).get("evidence") or "RESIDE"], "Customer data is not used to train or fine-tune Harborline or third-party models.")

    if topic == "cmek":
        if (profile.get("encryption") or {}).get("cmek"):
            return _answer(qid, "yes", ["CMEK"], "Customer-managed keys are available for data at rest.")
        g = ["NO-CMEK"] if "NO-CMEK" in gaps else []
        return _answer(
            qid, "partial", g,
            "Data at rest uses provider-managed keys. Customer-managed keys are not available yet.",
            residual="The bank cannot rotate or revoke a key it does not hold.",
            gaps=g,
        )

    if topic == "model_risk":
        ev = [(profile.get("model_risk") or {}).get("evidence") or "MODEL-CARD"]
        mr = profile.get("model_risk") or {}
        missing = []
        cited = []
        if not mr.get("model_card"):
            missing.append("no model card")
        if not mr.get("pin_version"):
            missing.append("model versions cannot be pinned")
        if not mr.get("human_approval_tools"):
            missing.append("no human approval tool for high-risk actions")
        if not mr.get("formal_committee_packet"):
            missing.append("no formal model-risk committee packet")
            if "NO-MRM-PACKET" in gaps:
                cited.append("NO-MRM-PACKET")
        present = []
        if mr.get("model_card"):
            present.append("a model card")
        if mr.get("pin_version"):
            present.append("pinned model versions")
        if mr.get("human_approval_tools"):
            present.append("human approval for " + ", ".join(mr["human_approval_tools"]))
        if missing:
            return _answer(
                qid, "partial", ev + cited,
                "In place: " + ", ".join(present or ["none"]) + ". Still open: " + "; ".join(missing) + ". Model alignment is not a substitute for these controls.",
                residual="A formal model-risk review is still outstanding.",
                gaps=cited,
            )
        return _answer(qid, "yes", ev, "Model card, pinned versions, human approval and a formal review packet are in place.")

    if topic == "industry":
        controls = required_controls(sector)
        auth = profile.get("authorizations") or {}
        claimed = []
        if auth.get("glba_program"):
            claimed.append("glba")
        if auth.get("hipaa_baa"):
            claimed.append("hipaa_baa")
        if auth.get("fedramp"):
            claimed.append("fedramp")
        bad = overclaims(sector, claimed + (["hipaa_baa"] if False else []), auth)
        # Honest pack never adds unauthorized badges.
        narrative_bits = []
        cited = []
        residual_bits = []
        if sector == "finance":
            narrative_bits.append(f"{customer} is a bank. The relevant overlay in this lab is a GLBA-style vendor review, long audit retention, SSO, and a ban on training on customer data.")
            if not auth.get("glba_program"):
                residual_bits.append("A documented GLBA-style program is not yet on file.")
            if "NO-MRM-PACKET" in gaps:
                cited.append("NO-MRM-PACKET")
                residual_bits.append("A formal model-risk packet is still outstanding.")
            narrative_bits.append("HIPAA or FedRAMP badges are not claimed; they would not close a bank review on their own, and Harborline is not FedRAMP authorized.")
        elif sector == "healthcare":
            narrative_bits.append(f"{customer} handles health records. The overlay is a HIPAA business associate agreement, minimum necessary access, at least six years of audit retention, SSO, and no training on PHI.")
            if not auth.get("hipaa_baa"):
                cited.append("BAA-UNSIGNED") if "BAA-UNSIGNED" in gaps else None
                residual_bits.append("A business associate agreement is not signed.")
            if "SHORT-AUDIT-RETENTION" in gaps:
                cited.append("SHORT-AUDIT-RETENTION")
                residual_bits.append("Audit retention is below the six-year healthcare floor used in this lab.")
            narrative_bits.append("A GLBA program is not offered as a substitute, and FedRAMP is not claimed.")
        elif sector == "public":
            narrative_bits.append("Public-sector deployments need in-jurisdiction residency, SSO, audit logs and no training on government data. FedRAMP is only claimed when an authorization exists.")
            if not auth.get("fedramp"):
                residual_bits.append("Harborline is not FedRAMP authorized.")
        else:
            narrative_bits.append("Sector controls should be taken from the system of record, not from a generic marketing list.")
        # also mention minimum necessary / retention if relevant
        if sector == "healthcare" and "minimum_necessary" in controls:
            narrative_bits.append("Role design must follow minimum necessary access to PHI.")
        decision = "yes" if not residual_bits else "partial"
        residual = " ".join(residual_bits)
        cited = [c for c in cited if c]
        return _answer(qid, decision, cited, " ".join(narrative_bits), residual=residual, gaps=cited)

    if topic == "subprocessors":
        subs = profile.get("subprocessors") or []
        ev = []
        cited = []
        lines = []
        unapproved = []
        for s in subs:
            lines.append(f"{s.get('name')} ({s.get('role')}) in {s.get('region')}, approved={s.get('approved')}")
            if s.get("approved") is False:
                unapproved.append(s)
        if "EVAL-VENDOR-REGION" in gaps and any("eval" in str(s.get("name") or "").lower() or s.get("role") == "offline-eval" for s in unapproved):
            cited.append("EVAL-VENDOR-REGION")
        if "TRANSCRIBE-EU" in gaps and any("transcrip" in str(s.get("name") or "").lower() or s.get("region") == "eu-west-1" for s in unapproved):
            cited.append("TRANSCRIBE-EU")
        ev.extend(cited)
        body = "Subprocessors: " + "; ".join(lines) + "."
        if unapproved:
            return _answer(
                qid, "partial", ev,
                body + " Unapproved subprocessors must be removed from the deployment or separately approved.",
                residual="Unapproved regional processors are still in the default package.",
                gaps=cited,
            )
        return _answer(qid, "yes", ev, body)

    raise KeyError(f"unknown topic {topic}")


def build(profile: dict, questionnaire: dict) -> dict:
    answers = [_for_question(q, profile) for q in questionnaire["questions"]]
    cited = sorted({g for a in answers for g in a.get("gaps") or []})
    return {
        "notice": NOTICE,
        "customer": (profile.get("customer") or {}).get("id"),
        "customer_name": (profile.get("customer") or {}).get("name"),
        "sector": (profile.get("customer") or {}).get("sector"),
        "answers": answers,
        "gaps_cited": cited,
        "n": len(answers),
    }
