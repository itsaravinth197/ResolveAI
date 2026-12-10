# 4-minute live demonstration

**Setup (before judges arrive):** run `./run.sh`, open `http://localhost:8000`, keep the Dashboard tab open. Delete old cases from *Cases* so the dashboard starts clean. Do not rely on internet access: the app needs none (fonts fall back to system fonts).

**Key message:** ResolveAI does not simply give answers. It investigates evidence, recognises uncertainty and explains what must happen next.

| Time | Do | Say |
|---|---|---|
| 0:00 | Show the landing page hero, click **Open the dashboard**. | "A customer paid ₹45,000 for a laptop. The courier says delivered. The customer says it never arrived. The seller agrees with the courier. Who is right? Most tools guess. We investigate." |
| 0:25 | Dashboard → sample **S1** → **Load case**. Point out the complaint, seller response, payment and delivery data on the Evidence tab if time allows. | "This is synthetic data: a confirmed payment, a delivered scan, and no OTP, signature or photo." |
| 0:45 | Click **Start investigation**. Let the five-agent progress list play. | "Payment, Fulfilment, Policy and Consistency agents each examine their records. A Coordinator combines their *structured* findings. No LLM decides anything." |
| 1:10 | **Overview** tab: read the headline "Insufficient evidence to decide" and the one-line rationale. | "It does not blame the seller or the customer. It says the delivered scan cannot show who received the parcel." |
| 1:30 | Scroll to **Evidence requested**. | "It asks for exactly four things: OTP, signature, photo, and a courier investigation, and says why each matters." |
| 1:50 | **Claims and contradictions** tab. | "Here is the contradiction: customer says not received, courier says delivered, marked unresolved, with each side's statement." |
| 2:05 | **Evidence graph** tab. | "Every claim, record, policy clause, contradiction and missing item is connected to the recommendation. Red means contradicts, amber dashed means unverified." |
| 2:25 | Open **What-if**. Tick *Courier provides a delivery OTP confirmation* → **Simulate**. | "Suppose the courier produces an OTP." |
| 2:40 | Read the before/after panel: *Insufficient evidence* → *Customer claim not supported*. Point at the purple **Simulated** labels. | "The recommendation flips, and it says why. This is hypothetical: it never touches the case record." |
| 2:55 | Untick it, tick *Courier confirms delivery to a different address* → **Simulate**. | "Now suppose the courier says it went to another address." |
| 3:05 | Result: *Refund recommended*, ₹45,000, requests drop to none. | "Same case, opposite outcome. Reviewers can see in advance which evidence would settle it." |
| 3:15 | Back to the workspace → **Report** → show the PDF preview, then **Audit**. | "A downloadable PDF with claims, evidence, findings, contradictions, policy basis and recommendation. And an audit trail." |
| 3:35 | Audit page: show **Hash chain intact**, expand one event's hashes. Mention the SIMULATION_RUN entry. | "Each event is hash-chained with SHA-256, so editing history is detected. To be precise, it proves records weren't altered afterwards, not that the evidence was authentic." |
| 3:50 | Close on the workspace → **Human review**. | "A person always decides. ResolveAI makes the decision evidence-backed, uncertain when it should be, and explainable." |

## If time is short or something fails
* Skip the second what-if and the graph.
* If the PDF preview is blank in the browser, click **Download PDF**.
* Backup scenarios: **S4** (phone damage; shows two unresolved contradictions, including a serial-number mismatch) and **S5** (two policy clauses conflict; what-if "Policy owner rules a clause does not apply" resolves it).

## Likely judge questions
* *"Is the AI deciding?"* The agents and decision rules are deterministic code. An LLM, if configured, only rewrites the final summary and is labelled. 
* *"Does it detect fraud?"* No. It identifies inconsistencies and missing evidence; it makes no fraud determination.
* *"Does the hash chain prove the evidence is real?"* No. It proves that stored records and files weren't modified after they were recorded.
* *"Is this tested?"* 34 backend tests; the UI was checked manually and by TypeScript build only.
