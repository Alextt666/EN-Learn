"""Listening material scripts (1–2 min each) for every module.

Each script is written around the module's target chunks so the listening step
naturally recycles the same language. Audio is generated locally with
`python -m app.tts_cli generate` and uploaded with `... upload`.
"""

MATERIAL_SCRIPTS: dict[str, str] = {
    "G1": (
        "Hi, I'm Alex, a frontend engineer with about six years of experience. I'm currently at "
        "Lingyizhihe, also known as Chuangliang, where I work on Magic Cut, a desktop video editor for "
        "short dramas and ad creatives. I mostly work on Electron desktop apps and AI-powered creation "
        "tools. Magic Cut is an Electron app that helps creators edit, preview and export videos in "
        "batches. My role is to build the core editing interactions, like the multi-track timeline, "
        "and keep it smooth when there are hundreds of media assets. The tricky part is keeping "
        "performance and memory under control at the same time. I also write supporting Go and PHP "
        "services, so I can debug across the client and the backend. Lately I've been working on AI "
        "features like video generation and speech-to-text workflows. Happy to go into more detail if "
        "that's useful. Could you tell me a bit about your team and what you're working on?"
    ),
    "G2": (
        "Okay, let's get started. Quick update from my side. I've finished the login refactor, and "
        "I'm now working on the new dashboard. I'm on track to finish by Friday. However, I'm blocked "
        "on the API key from the payment team until they approve our request. Could you help me "
        "unblock that after the meeting? Also, I'd like to add one thing here. The testing environment "
        "has been unstable since Monday, so please check your results carefully. That's a fair point, "
        "but I see it a bit differently. We may need one more day to be safe. Let's take that offline "
        "and check the details. Does Thursday at three work for you? Great. Let me follow up with you "
        "after the meeting."
    ),
    "S1": (
        "Thanks for sharing the idea. Just to make sure I understand correctly, you're saying we need "
        "a way for users to export their data to a spreadsheet. Could you clarify what you mean by "
        "all data? Does that include history records? What's the scope of this? Does it include the "
        "admin side, or only the user side? What does success look like for this? Is this a must-have "
        "for launch, or can it wait until the next release? I also want to ask: what problem are we "
        "trying to solve here? If it's about reporting, maybe we don't need a full export. Do we have "
        "any existing data or docs on this? Let me play that back to you: one-click export, current "
        "records only, user side first. I'll write up the open questions and share them with the "
        "team. Who else should be in the loop on this?"
    ),
    "S2": (
        "We looked at two ways to build this. There are two options here, and each has trade-offs. "
        "Option A is to extend the existing service. It's simpler to build, but harder to maintain as "
        "the traffic grows. Option B is a separate service. It scales better, but it costs more "
        "upfront, and the team needs time to learn it. The main risk with B is that we don't have much "
        "experience with it yet. My recommendation would be option A for now, because we can ship it "
        "in three weeks and learn from real usage. I'd go with option A unless the traffic doubles in "
        "the next quarter. Before we commit, what's the cost of getting this wrong? Let's validate "
        "that assumption before we commit. Could we start with a small prototype and revisit later?"
    ),
    "S3": (
        "Hi team, quick update on the checkout issue. We're seeing an issue where some orders are "
        "shown as paid even when the payment failed. It affects about two percent of users, mostly on "
        "Android. It started after yesterday's release. I've reproduced it on the test server, so we "
        "know the steps. We're looking into it right now, and we'll have an update in thirty minutes. "
        "We expect to have it fixed by six tonight. The root cause was a missing check in the callback "
        "handler. This will push the release by about one day. We can hit the date if we drop the new "
        "coupon feature, or we can ship both on Monday. Let me know which you prefer."
    ),
    "A1": (
        "Let me explain how we plan to use the model in our support tool. The model is good at "
        "summarizing long tickets and drafting replies, but it struggles with calculations and policy "
        "details. It works well when the question is simple and the context is clear, but it breaks "
        "down when the input is vague or has many exceptions. It can suggest a reply, but it can't "
        "approve a refund on its own. In our tests, it got about eighty-five percent of answers right. "
        "That looks good, but I wouldn't rely on it for billing issues without a check. We'd need a "
        "human in the loop for anything involving money or account changes. For simple questions, a "
        "simpler approach might be enough. Let me show you a quick example."
    ),
    "A2": (
        "Here's where we are with the evaluation. We're tracking accuracy and response time as our "
        "main metrics. On the test set, the benchmark score improved by six points, from seventy-eight "
        "to eighty-four percent. That looks good on paper, but it doesn't reflect real usage, because "
        "our users ask longer questions. We need a labeled dataset of at least two thousand examples "
        "before we trust the number. Let's set a launch bar of ninety percent accuracy on the eval set "
        "for common questions. On the cost side, latency is around eight hundred milliseconds per "
        "request, and the cost works out to about two dollars per thousand calls. Can we cache the "
        "results to cut costs? The data quality is the bottleneck here. We should re-run the eval "
        "before we ship."
    ),
    "H1": (
        "Let me confirm the specs before we move forward. The dimensions are one hundred by sixty by "
        "twelve millimeters, and power consumption should stay under five watts. It needs to support "
        "USB-C and Bluetooth interfaces. Could you send us the latest spec sheet so we can compare it "
        "with our design? What's included in the first sample? Just the board, or the full enclosure "
        "as well? Can you confirm the lead time for the sample? We need the sample by January tenth "
        "to stay on schedule. Please flag any deviations from the spec in advance. Once the sample "
        "passes testing, we'll move to mass production. Any questions before we close the call?"
    ),
    "H2": (
        "Hi, we need to talk about the last batch. We found an issue during testing on twelve units. "
        "About three percent of the batch failed the power-on test. This doesn't meet our acceptance "
        "criteria. What's the root cause of this issue, and what corrective actions are you taking? "
        "Please send us an 8D report by Friday. We need to hold the shipment until this is resolved. "
        "Can you replace the defective units from the next production run? Let's schedule a call on "
        "Wednesday to walk through the findings. We need a clear timeline for the fix, including when "
        "the new parts will be ready. We value the partnership, but we can't accept the same issue "
        "twice."
    ),
    "N1": (
        "Thanks for the proposal. I appreciate the interest, but we can't go that low. That's below "
        "our cost, to be honest. How did you arrive at that number? Is it based on a competitor's "
        "price? If you can commit to five thousand units a year, we can offer a five percent discount. "
        "We can offer a discount if you increase the order volume, and we can also include two years "
        "of support. That's the best we can do on price. Instead of cutting the price, we could add "
        "free training for your team. Our offer is valid until the end of the month. Let me check "
        "with my team and get back to you tomorrow. I think we're close. Let's find a middle ground."
    ),
    "N2": (
        "Let's talk about delivery and payment. What's your required delivery date? Our standard lead "
        "time is eight weeks, but we can shorten it to six weeks if we expedite. The earliest we can "
        "ship is March fifteenth. Our standard payment terms are thirty days net. For a first order, "
        "we'd need a thirty percent deposit upfront. If you can pay fifty percent upfront, we can "
        "hold the price for six months. Can we split the payment into milestones, for example after "
        "the sample is approved and after the first shipment? What if we pay earlier in exchange for "
        "a longer warranty? That's possible. Let's put the agreed terms in writing so both teams can "
        "review them."
    ),
    "N3": (
        "We have some concerns about clause seven, the limitation of liability. Could you walk us "
        "through this clause? As written, this puts too much risk on our side, because our liability "
        "is unlimited while yours is capped. We'd propose changing it to a cap equal to the contract "
        "value. We also need a clearer definition of delivery. Does it mean when the goods leave your "
        "factory, or when they arrive at our warehouse? That's a deal-breaker for us if it's the first "
        "one. What's your flexibility on this point? Our legal team will need to review this before "
        "we sign. Let's mark this as open and come back to it after the call. Can we cap our liability "
        "at the total contract value?"
    ),
    "N4": (
        "Let me summarize where we are. We can accept that, provided that you confirm the delivery "
        "date in writing. In exchange for a five percent discount, we'd need a two-year warranty. "
        "We're willing to move on the payment terms, but not on the price. That's our final offer. "
        "Let me make sure I have this right. So we've agreed on the unit price, the delivery schedule "
        "and the payment terms. The remaining open item is the training plan. Who will own the "
        "training plan, and by when? I'll send over a summary by end of day. It's been a productive "
        "discussion. Thanks for your flexibility."
    ),
}
