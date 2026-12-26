# Worked examples from the v2 memory replay

These three synthetic incidents illustrate the difference between suggesting a category and finding a procedure that applies. The 26 December replay used the frozen classifier and lexical retrieval. [Full test output](../eval/synthetic-v2/test.json) · [Archived v1 examples](examples-v1.md)

## INC0100808 — routine

Work portal never appears over remote access. Please take a look when you can. My connection is showing as up, but I cannot get beyond the loading screen for the internal portal. Observed during the check: the profile still lists the previous gateway. The displayed code is VPN-201. This affects Corporate Workspace in Prod. Several teams are affected. The task is time-critical now.

Relay suggested **Network / VPN**, with priority **P1**. The classification route was `local` and the analyst decision remained open. The resolution disposition was `review`.

Historical candidates included INC0100401, INC0100111, INC0100481, INC0100105, INC0100296.

**Import the approved gateway profile**

1. Confirm that the profile still lists the previous gateway. (`KB0001-W1`, version 2025-12-18)
2. Import the approved gateway profile. (`KB0001-W1`, version 2025-12-18)
3. Repeat the original action and confirm the symptom has cleared. (`KB0001-W1`, version 2025-12-18)

Follow-up questions included

- Can you confirm whether the portal names a previous phone?
- Can you confirm whether device time differs from the portal clock?

## INC0100845 — clarification needed

Unable to start work after remote sign-in. Please take a look when you can. Remote access says I am connected, but the internal pages for my morning tasks do not come up. I have not checked the relevant configuration yet; please ask for the needed details. This affects Finance Workspace in Prod. One team is affected. The task is time-critical now.

Relay suggested **Network / VPN**, with priority **P2**. The classification route was `local` and the analyst decision remained open. The resolution disposition was `clarify`.

Historical candidates included INC0100000, INC0100851, INC0100370, INC0100829, INC0100083.

Relay withheld a resolution path.

Follow-up questions included

- Can you confirm whether the trigger shows paused after maintenance?
- Can you confirm whether the schedule displays a different time zone?

## INC0101067 — unseen cause

Connected status without usable internal access. Here is what I can reproduce on my side: The remote session reports success, although internal resources remain inaccessible from this device. The reporter has been unable to open the internal start page during this morning's remote session. This affects Finance Workspace in Prod. Only a few users are affected. The task can wait for the next scheduled support window.

Relay suggested **Network / VPN**, with priority **P4**. The classification route was `local` and the analyst decision remained open. The resolution disposition was `clarify`.

Historical candidates included INC0100370, INC0100662, INC0100594, INC0100725, INC0100415.

Relay withheld a resolution path.

Follow-up questions included

- Can you confirm whether device time differs from the portal clock?
- Can you confirm whether approvals appear only when the app is open?
