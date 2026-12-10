import csv
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT = Path("work/it_ticket_dataset")
OUT.mkdir(parents=True, exist_ok=True)

# Each row pairs two diagnoses for the same visible symptom. A clue is followed by its remedy.
CATALOG = """Network|VPN|VPN Client|Network Ops|private sites are unreachable|tunnel connects but payroll times out|the profile still lists the previous gateway|Obsolete gateway profile|Import the approved gateway profile|IP addresses work but internal names fail|Missing internal DNS suffix|Restore the managed DNS suffix
Network|Wireless|Campus Wi-Fi|Network Ops|office wireless disconnects|workstation keeps dropping off staff Wi-Fi|the issue follows one desk between meetings|Access point coverage gap|Move the device into the surveyed coverage area|the wireless profile lists the retired network|Retired network profile|Select the current managed wireless profile
Network|Name resolution|Corporate DNS|Network Ops|the internal site cannot be found|browser cannot locate the intranet host|only the old hostname fails|Retired hostname alias|Update the bookmark to the published hostname|a second device resolves the same name|Stale local resolver cache|Refresh the device resolver cache
Identity|Single sign-on|Identity Portal|Identity Ops|sign-in returns to the welcome page|login keeps circling back to the start|device time differs from the portal clock|Device clock skew|Synchronize the device clock with the managed time source|a private browser window works|Stale browser session|Clear the portal session and sign in again
Identity|Multifactor|Authenticator|Identity Ops|approval prompt never arrives|sign-in waits indefinitely for approval|the portal names a previous phone|Old device registration|Complete the approved device replacement workflow|approvals appear only when the app is open|Notifications paused|Enable authenticator notifications in the device settings
Identity|Entitlements|Access Hub|Identity Ops|the workspace is missing|requested workspace is absent from the list|the assigned role ended yesterday|Expired role assignment|Request renewal of the role through the access owner|the role is active but the tenant name is different|Wrong tenant selected|Switch to the assigned organization tenant
Collaboration|Mail sync|Outlook|Messaging Ops|inbox has stopped updating|new messages show on webmail only|the status bar reads working offline|Offline mode enabled|Switch the mail client to online mode|only one cached folder fails to update|Stale folder cache|Refresh the affected folder from the server
Collaboration|Calendar|Team Calendar|Messaging Ops|a meeting displays at the wrong hour|invite time differs between devices|all events shift by the same interval|Calendar time zone mismatch|Select the correct calendar time zone|only one recurring series is affected|Stale series exception|Have the organizer reissue the affected occurrence
Collaboration|File sharing|Team Drive|Collaboration Ops|a shared document will not open|a colleague's document link fails|the link shows a passed end date|Expired sharing link|Ask the owner for a new scoped link|the document opens in the work browser profile|Personal profile selected|Open the link using the authorized work profile
Endpoint|Printing|Print Center|Endpoint Ops|the print job stays queued|printer accepts a job but no pages appear|the default queue shows a retired room number|Retired print queue|Select the active queue from the printer directory|the printer panel shows a paper size prompt|Media size mismatch|Match the job paper size to the loaded tray
Endpoint|Audio|Meeting Client|Endpoint Ops|others cannot hear the microphone|call joins with no outgoing audio|the input meter follows a disconnected headset|Wrong input device|Select the active microphone in meeting settings|the OS privacy panel lists access as denied|Microphone permission disabled|Enable microphone access for the approved meeting client
Endpoint|Device updates|Device Center|Endpoint Ops|the monthly update will not finish|device update stops before completion|the device reports little free disk space|Insufficient update space|Use approved cleanup and rerun the update|the device is awaiting a maintenance restart|Pending restart|Save work and complete the scheduled restart
Business Apps|Payroll|Payroll Portal|Business Systems|the payslip view is empty|the payroll page loads without a statement|the selected pay period is in the future|Incorrect pay period|Select the last published pay period|the employee transfer is absent from the payroll roster|Roster sync delay|Have payroll operations rerun the approved roster sync
Business Apps|ERP reporting|ERP Reports|Business Systems|the report contains no rows|the report completes with an empty result|the saved filter excludes the active cost center|Obsolete report filter|Reset the saved cost center filter|the data refresh monitor shows yesterday's load|Delayed reporting extract|Have reporting operations replay the scheduled extract
Business Apps|Issue tracking|Jira|Business Systems|a work item is missing from the board|search finds an issue the board does not show|the board filter excludes the project key|Board filter mismatch|Have the owner include the project in the board filter|the status has no mapped board column|Unmapped workflow status|Map the existing status to the appropriate board column
Business Apps|Expenses|Expense Desk|Business Systems|the claim cannot be submitted|expense submission stops at review|the receipt attachment is above the size limit|Oversized receipt|Attach a smaller legible receipt|the claim still lists a retired cost code|Inactive expense code|Choose an active approved cost code
Platform|Job scheduling|Job Console|Platform Ops|the scheduled task did not start|scheduled run absent from the activity log|the trigger shows paused after maintenance|Paused trigger|Have the job owner resume the approved schedule|the schedule displays a different time zone|Schedule time zone mismatch|Correct the schedule time zone and verify the next run
Platform|Storage|File Vault|Storage Ops|saving a file fails|write operation stops before completion|the usage meter shows the workspace at capacity|Workspace quota reached|Move eligible files to the approved archive|the mapped path points to an archived share|Archived share mapping|Map the current writable workspace
Platform|Data refresh|Analytics Hub|Data Ops|the dashboard still shows yesterday's data|metrics have not changed after refresh|the upstream file arrived after the load window|Late source delivery|Run the approved refresh after source arrival|the data view points to last month's snapshot|Pinned snapshot|Switch the view to the current published dataset
Platform|Build queue|Build Console|Platform Ops|the build is stuck waiting|queued build never gets a worker|the pool has no available workers|Worker pool offline|Have the pool owner restore an approved worker|the job requests an obsolete worker label|Retired worker label|Select the supported worker label in job settings"""

DRAFT_IDS = {2, 15}
GAP_IDS = {14, 36}
EXTRA = {
    0: ("IPv6 route preference", "only the dual-stack office segment is affected"),
    7: ("Calendar connector regression", "only meetings imported through the new connector shift"),
    12: ("Statement renderer regression", "the alternate accessible view opens the statement"),
    17: ("Storage namespace migration fault", "only folders moved in the recent migration fail"),
}
SAFE_FIELDS = ("ticket_id title description symptoms error_code application environment "
               "application_version operating_system affected_users_count business_impact "
               "urgency created_at sensitivity").split()
AUDIT_FIELDS = ("run_id timestamp ticket_id input_text predicted_category predicted_subcategory "
                "predicted_priority confidence top_matches recommendation low_confidence_flag "
                "reviewer_decision processing_time_ms diagnostic_questions diagnostic_answers "
                "detected_conflicts escalation_reason evidence_ids resolved_at resolution_outcome").split()
FEEDBACK_FIELDS = "run_id match_ticket_id verdict reviewer timestamp".split()

# Times are in minutes after the origin
ORIGIN = datetime(2026, 1, 5, 8, tzinfo=timezone.utc)
DAY = 1440

# Same random generator as the JavaScript version (do not replace with `random`)
seed = 194


def rand(n):
    global seed
    seed = (seed * 1664525 + 1013904223) & 0xFFFFFFFF
    return seed * n >> 32


def pick(items):
    return items[rand(len(items))]


def cap(s):
    return s[0].upper() + s[1:]


def make_id(prefix, n, width=4):
    return prefix + str(n).zfill(width)


def stamp(minutes):
    return (ORIGIN + timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M")


def write(filename, rows, fields=None):
    fields = fields or list(rows[0])
    with open(OUT / filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
        writer.writerow(fields)
        writer.writerows([row.get(k, "") for k in fields] for row in rows)


kb, tickets, key, tax, queries = [], [], [], [], []
seen = set()

for c, line in enumerate(CATALOG.split("\n")):
    (category, subcategory, application, group, sym1, sym2,
     clue0, cause0, fix0, clue1, cause1, fix1) = line.split("|")
    tax.append({"category": category, "subcategory": subcategory,
                "default_priority": "P3", "default_group": group})
    clues, causes, fixes = [clue0, clue1], [cause0, cause1], [fix0, fix1]

    # Knowledge base articles
    for b in range(2):
        num = c * 2 + b + 1
        needs_owner = re.search(r"owner|operations|approved worker", fixes[b], re.I)
        article = {
            "kb_id": make_id("KB", num),
            "title": fixes[b],
            "symptoms": f"{sym1}; {clues[b]}",
            "steps": f"1. Confirm that {clues[b]}. 2. {fixes[b]}. "
                     "3. Repeat the original action and confirm the symptom has cleared.",
            "category": category,
            "subcategory": subcategory,
            "application": application,
            "last_reviewed": "2025-12-18",
            "owner_group": group,
            "root_cause_id": make_id("RC", num, 3),
            "applicable_versions": "5.2, 5.3" if b else "5.1, 5.2",
            "approval_status": "Draft" if num in GAP_IDS or num in DRAFT_IDS else "Approved",
            "risk_level": "Medium" if needs_owner else "Low",
            "required_permissions": "Service owner" if needs_owner else "Authorized user",
            "diagnostic_question": f"Can you confirm whether {clues[b]}?",
            "expected_diagnostic_answer": "Yes",
            "superseded_by": "",
            "sensitivity": "Restricted" if c == 12 else "Normal",
            "label_source": "synthetic",
        }
        kb.append(article)
        if c < 8 and b == 0:
            kb.append({**article,
                       "kb_id": make_id("KB", 41 + c),
                       "title": "Legacy guidance: " + fixes[b],
                       "applicable_versions": "4.8",
                       "approval_status": "Deprecated",
                       "last_reviewed": "2024-02-01",
                       "superseded_by": article["kb_id"]})

    # Tickets. The order of rand()/pick() calls matters.
    for si, split, total in [(0, "Historical", 50), (1, "Validation", 5), (2, "Test", 10)]:
        for j in range(total):
            grouped = j < 20 if si == 0 else j < 2
            batch_idx = j % 5 if si == 0 else (j + si * 2) % 5
            b = batch_idx % 2 if grouped else (j + c) % 2
            num = 2 * c + b + 1
            novel = si == 2 and j == 9 and c in EXTRA
            gap = not novel and num in GAP_IDS
            cause = EXTRA[c][0] if novel else causes[b]
            clue = EXTRA[c][1] if novel else clues[b]
            root = (make_id("RC", 41 + list(EXTRA).index(c), 3) if novel
                    else make_id("RC", num, 3))
            ambiguous = not novel and (j == 27 if si == 0 else j == 3)
            failed = not gap and not novel and (j in (25, 33) if si == 0 else j == 4)
            scope = 1 + (c + j + si) % 4
            priority = f"P{scope}"
            impact = ["High", "High", "Medium", "Low"][scope - 1]
            urgency = ["High", "Medium", "Medium", "Low"][scope - 1]
            dg = make_id("DG", 5 * c + batch_idx + 1) if grouped else ""
            wide = grouped and c % 2 == 0 and batch_idx == 0
            env = ["Prod", "UAT", "Dev"][batch_idx % 3] if grouped else pick(["Prod", "UAT", "Dev"])

            if grouped:
                offset = j // 5 * 2 if si == 0 else si * 300 + j
                time = (c * 5 + batch_idx) * DAY + offset
            else:
                if si == 0:
                    days = 105 + rand(32)
                elif si == 1:
                    days = 145 + rand(9)
                else:
                    days = 160 + rand(20)
                time = days * DAY + rand(650)

            if si == 0:
                status = "Resolved"
            elif gap or novel:
                status = "Open"
            else:
                status = ["Open", "In Progress", "Resolved", "Closed"][(c + j) % 4]
            completed = status in ("Resolved", "Closed")
            parity = (j // 4 + c) % 2 if si == 0 else (si + j + c) % 2
            handling = "Manual" if parity else "AI-assisted"

            response = time + 3 + rand(20)
            rec = response + 1 + rand(8)
            end = rec + 15 + rand(150)
            symptom = pick([sym1, sym2])
            device = pick(["Windows 11", "macOS 15", "Windows 10"])
            if grouped:
                version = "5.2"
            else:
                version = pick(["5.2", "5.3"] if b else ["5.1", "5.2"])
            code = "" if ambiguous else (
                re.sub(r"[^A-Za-z]", "", subcategory)[:3].upper() + f"-{201 + c}")
            context = pick(["during the morning shift", "after lunch",
                            "on the workstation in our meeting room",
                            "while preparing the daily handoff", "during the afternoon shift",
                            "when I signed in today", "during a scheduled check",
                            "while covering the support desk"])
            if si == 0:
                phrase = pick(["I noticed", "Our team reported",
                               "The service desk observed", "A colleague confirmed"])
            elif si == 1:
                phrase = pick(["Support request:", "A user called because",
                               "We need help because"])
            else:
                phrase = pick(["Could someone investigate?", "Following up from the desk:",
                               "I can reproduce this:", "During handoff we found"])

            desc = f"{phrase} {symptom} {context}. "
            desc += "I have no further diagnostic detail yet." if ambiguous else f"{cap(clue)}."
            if code and j % 3 == 0 and not failed:
                desc += f" The displayed code is {code}."
            if failed:
                desc += (f" The support desk already asked me to try this step: {fixes[b]}. "
                         "I tried it and the symptom stayed the same.")
            title = pick([cap(symptom), f"{application} — {symptom}", f"{cap(symptom)} in {env}"])
            if f"{title}|{desc}" in seen:
                desc += f" Reported from desk {100 + rand(9000)}."
            seen.add(f"{title}|{desc}")

            success = completed and not gap and not novel and not (si == 0 and j >= 20 and j % 11 == 0)
            workaround = success and j % 13 == 0
            if not completed:
                notes = ""
            elif gap:
                notes = "Service recovered before investigation. No verified durable fix was recorded."
            elif not success:
                notes = (f"Tried the recorded procedure: {fixes[b]}. "
                         "The same symptom returned during verification.")
            elif workaround:
                notes = ("Used the approved alternate workstation to complete the task. "
                         "The original workstation still needs review.")
            else:
                notes = f"{fixes[b]}. The reporter repeated the original task successfully."

            offset_id = j if si == 0 else 50 + j if si == 1 else 55 + j
            ticket_id = make_id("INC", 100000 + (c * 65 + offset_id) * 37 % 1301, 7)

            resolution_category = ""
            if status == "Resolved" and success:
                if workaround:
                    resolution_category = "Workaround"
                elif re.search(r"select|switch|choose", fixes[b], re.I):
                    resolution_category = "Config change"
                else:
                    resolution_category = "Fix"

            # All three rand() calls must run when not wide, as in the JavaScript array
            if wide:
                affected = 25 + rand(80)
            else:
                affected = [55 + rand(60), 8 + rand(20), 2 + rand(4), 1][scope - 1]

            risk = ""
            if completed and not gap and not novel:
                risk = next(k["risk_level"] for k in kb if k["kb_id"] == make_id("KB", num))

            ticket = {
                "ticket_id": ticket_id,
                "title": title,
                "description": desc,
                "category": category,
                "subcategory": subcategory,
                "priority": priority,
                "application": application,
                "environment": env,
                "assignment_group": group,
                "status": status,
                "created_at": stamp(time),
                "first_response_at": "" if status == "Open" else stamp(response),
                "recommended_at": stamp(rec) if handling == "AI-assisted" and status != "Open" else "",
                "resolved_at": stamp(end) if completed else "",
                "resolution_notes": notes if status == "Resolved" else "",
                "resolution_category": resolution_category,
                "kb_article_id": make_id("KB", num) if (status == "Resolved" and success
                                                        and num not in DRAFT_IDS
                                                        and not workaround) else "",
                "duplicate_group_id": dg,
                "sensitivity": "Restricted" if c == 12 or (not grouped and j % 13 == 6) else "Normal",
                "label_source": "synthetic",
                "root_cause": cause,
                "root_cause_id": root,
                "error_code": code,
                "symptoms": symptom,
                "application_version": version,
                "operating_system": device,
                "affected_users_count": affected,
                "business_impact": impact,
                "urgency": urgency,
                "resolution_success": str(success).lower() if completed else "",
                "resolution_risk": risk,
                "handling_mode": handling,
                "dataset_split": split,
                "incident_group_id": make_id("IG", c // 2 + 1) if wide else "",
            }
            tickets.append(ticket)

            if si:
                queries.append({**{f: ticket[f] for f in SAFE_FIELDS}, "split": split})
                if novel:
                    case_type = "unseen cause"
                elif gap:
                    case_type = "knowledge gap"
                elif ambiguous:
                    case_type = "clarification needed"
                elif failed:
                    case_type = "failed prior attempt"
                elif dg:
                    case_type = "known incident follow-up"
                else:
                    case_type = "routine"
                if novel or gap:
                    expected = "Escalate for investigation"
                elif ambiguous:
                    expected = "Ask a diagnostic question"
                elif failed:
                    expected = "Review the failed step and clarify before retrying"
                else:
                    expected = "Inspect compatible evidence"
                key.append({"ticket_id": ticket_id, "dataset_split": split,
                            "root_cause_id": root, "duplicate_group_id": dg,
                            "case_type": case_type, "diagnostic_answer": clue,
                            "expected_behavior": expected})

tickets.sort(key=lambda t: (t["created_at"], t["ticket_id"]))
write("tickets.csv", tickets)
write("kb_articles.csv", kb)
write("taxonomy.csv", tax)
write("audit_log.csv", [], AUDIT_FIELDS)
write("feedback.csv", [], FEEDBACK_FIELDS)
for split in ("Validation", "Test"):
    write(f"{split.lower()}_inputs.csv", [q for q in queries if q["split"] == split], SAFE_FIELDS)
write("evaluation_key.csv", key)

# Sanity checks
hist = [t for t in tickets if t["dataset_split"] == "Historical"]
by_id = {t["ticket_id"]: t for t in tickets}
assert len(by_id) == 1300
assert Counter(t["dataset_split"] for t in tickets) == {"Historical": 1000, "Validation": 100, "Test": 200}
assert len({(t["title"], t["description"]) for t in tickets}) == 1300
assert len({k["kb_id"] for k in kb}) == 48
assert len({t["root_cause_id"] for t in tickets}) == 44
assert len({t["incident_group_id"] for t in tickets if t["incident_group_id"]}) == 10
assert len({t["duplicate_group_id"] for t in tickets if t["duplicate_group_id"]}) == 100
assert len(tax) == 20 and len({x["category"] for x in tax}) == 6
for split in ("Historical", "Validation", "Test"):
    per_sub = Counter(t["subcategory"] for t in tickets if t["dataset_split"] == split)
    assert len(set(per_sub.values())) == 1
for t in tickets:
    assert not t["resolved_at"] or t["created_at"] < t["resolved_at"]
    assert not t["kb_article_id"] or any(
        k["kb_id"] == t["kb_article_id"] and k["approval_status"] == "Approved"
        and k["root_cause_id"] == t["root_cause_id"] for k in kb)
for k in key:
    if k["duplicate_group_id"]:
        created = by_id[k["ticket_id"]]["created_at"]
        assert any(h["duplicate_group_id"] == k["duplicate_group_id"]
                   and h["resolved_at"] < created for h in hist)
    if k["case_type"] == "unseen cause":
        assert not any(t["root_cause_id"] == k["root_cause_id"] for t in hist)

print(json.dumps({
    "split": Counter(t["dataset_split"] for t in tickets),
    "categories": Counter(t["category"] for t in tickets),
    "priorities": Counter(t["priority"] for t in tickets),
    "cases": Counter(k["case_type"] for k in key),
    "handling": Counter(t["handling_mode"] for t in hist),
}))