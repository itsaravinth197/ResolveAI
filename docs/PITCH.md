# ResolveAI: hackathon pitch

**Tagline.** Every decision deserves evidence.

**The problem.** E-commerce disputes about payments, deliveries and refunds sit across five sources: the customer, the seller, the payment gateway, the courier and the policy. They conflict, and the proof that would settle them is often missing. Manual review is slow and opaque; a chatbot that "just decides" is confident without evidence.

**Our idea.** An AI that investigates instead of answering. Five agents (Payment, Fulfilment, Policy, Evidence Consistency, and an Investigation Coordinator) examine structured evidence. The coordinator reports their disagreements, requests what is missing, and recommends a next step a human can approve.

**What makes it different**
1. *Uncertainty is a first-class outcome.* "Insufficient evidence, here is exactly what to request and why" is a valid, useful answer.
2. *What-if simulator.* Reviewers add hypothetical evidence (a courier OTP, a wrong-address finding, a second settlement) and see how the recommendation, sufficiency and requests change. Simulations are labelled and never contaminate the record.
3. *Traceable reasoning.* Contradictions, claim↔evidence graph, verbatim policy citations, and a stated sufficiency method with its limits.
4. *Tamper-evident audit trail.* SHA-256 hash chain that also checks stored results and uploaded files, honest about proving integrity rather than authenticity.
5. *Decisions are code, not vibes.* Rule-based agents are deterministic and testable. The LLM is optional and limited to wording.

**Demo in one line.** A ₹45,000 laptop marked delivered with no recipient proof: ResolveAI refuses to blame either side, requests four specific proofs, and shows that a courier OTP would end the dispute against the customer while a wrong-address finding would end it in the customer's favour.

**What is real today.** Working full-stack app: case intake, uploads, five agents, evidence requests, contradictions, graph, simulator, audit chain, PDF report, dashboard, five synthetic scenarios, 34 passing backend tests.

**What is not claimed.** No live gateway or courier integrations, no image forensics, no fraud scoring, no accuracy or scale benchmarks, no authentication. These are listed as future work.

**Where it goes next.** Gateway and courier connectors, reviewer queues and roles, multilingual complaints, forensic metadata agents, anchored audit heads.
