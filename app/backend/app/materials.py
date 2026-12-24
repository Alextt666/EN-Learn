"""Listening material scripts (1–2 min each) and comprehension quizzes.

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
        "Okay, let's get started. Quick update from my side. I've finished the timeline refactor, and "
        "I'm now working on batch export for Magic Cut. I'm on track to finish by Thursday. However, "
        "I'm blocked on the Windows file lock issue until the native team replies. Could you help me "
        "unblock the MCE export test environment? Also, I'd like to add one thing here. The memory "
        "usage goes up when we preview hundreds of clips, so please test with a large project. That's "
        "a fair point, but I see it a bit differently. We may need one more day to be safe. Let's take "
        "the memory issue offline and check the details. Does Thursday at three work for you? Great. "
        "Let me follow up with you after the meeting."
    ),
    "S1": (
        "Thanks for sharing the idea. Just to make sure I understand correctly, you're saying we need "
        "batch export for multiple episodes. Could you clarify what you mean by one-click batch? Does "
        "it mean exporting all episodes with the same template? What's the scope of this? Does it "
        "include preview and export, or just export? What does success look like for this? Is this a "
        "must-have for launch, or can it wait for the next version? I also want to ask: what problem "
        "are we trying to solve here? If it's about saving time for short drama teams, maybe we can "
        "start with a simpler template. Do we have any existing data or docs on this? Let me play that "
        "back to you: multi-episode export, same template, export only. I'll write up the open "
        "questions and share them with the team. Who else should be in the loop on this?"
    ),
    "S2": (
        "We looked at two ways to handle batch export in Magic Cut. There are two options here, and "
        "each has trade-offs. Option A is to run export in the main process. It's simpler to build, "
        "but it's risky because heavy work can freeze the UI. Option B is to run it in a separate "
        "process. The upside is it's safer, but the downside is it adds IPC overhead. We also talked "
        "about a web version. A web version is easier to update, but it can't access local files as "
        "freely. The main risk with the current plan is memory pressure during large exports. My "
        "recommendation would be option B, because stability matters more than speed here. I'd go "
        "with a worker pool unless the project size stays small. What's the cost of getting this "
        "wrong? Could we start with a prototype and revisit later? Let's validate that assumption "
        "before we commit."
    ),
    "S3": (
        "Hi team, quick update on the export issue. We're seeing an issue where export fails when the "
        "file name contains Chinese characters. It affects about three percent of Windows users, and "
        "it started after the last desktop release. I've reproduced it on Windows 11, so we know the "
        "steps. We're looking into it right now, and we'll have an update in thirty minutes. We expect "
        "to have it fixed by six tonight. The root cause was a file lock left by the download task. "
        "This will push the release by about one day. We can hit the date if we drop the new preset "
        "feature, or we can ship both on Monday. Let me know which you prefer."
    ),
    "A1": (
        "Let me explain how we plan to use the model in Magic Cut. The model is good at finding "
        "highlights in long videos, but it struggles with fast cuts and action scenes. The highlight "
        "model works well on dialogue scenes, but breaks down on fast cuts. It can generate a first "
        "draft of the cut, but it can't guarantee brand safety on its own. It also tends to miss "
        "context when the subtitle is short. In our tests, it got about eighty percent of highlights "
        "right. That looks good, but I wouldn't rely on it for final export without a check. We'd "
        "need a human in the loop for final review. For simple cuts, a rule-based approach might be "
        "enough. That's still a research problem, not a product feature. Let me show you a quick "
        "example from the last episode."
    ),
    "A2": (
        "Here's where we are with the evaluation of the highlight model. We're tracking accuracy and "
        "response time as our main metrics. On the test set, the benchmark score improved by six "
        "points, from seventy-four to eighty percent. That looks good on paper, but it doesn't reflect "
        "real usage, because our users upload very different kinds of videos. We need a labeled "
        "dataset of at least two thousand examples before we trust the number. Let's set a launch bar "
        "of eighty-five percent accuracy on the eval set for dialogue scenes. On the cost side, "
        "latency is around forty seconds per video, and the cost works out to about three dollars per "
        "thousand calls. Can we cache the results to cut costs? The data quality is the bottleneck "
        "here. We should re-run the eval before we ship."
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
    "D1": (
        "Hey, are you done with your warm-up? Let's warm up with some light cardio first. Today is "
        "push day for me — bench press first. How many sets and reps are you doing? I usually do four "
        "sets of eight to ten reps. Could you spot me on this set? Thanks. My friend is doing "
        "deadlifts today. Make sure you keep your back straight during deadlifts. I'm still working "
        "on my first pull-up, so I do assisted ones. I'm going for a new personal best on squats "
        "today. What's your training split this week? Don't forget to stretch after your workout."
    ),
    "D2": (
        "Hey, how's your diet going? I'm trying to eat more protein to build muscle. How much protein "
        "do you get per day? I usually have a protein shake after training. Which protein powder do "
        "you recommend — whey or plant-based? I try to eat chicken, eggs and tofu for protein. Do you "
        "take creatine? I'm cutting right now, so I'm watching my calories. And I'm bulking in "
        "winter, so I need a calorie surplus. What do you eat before a workout? I usually have a "
        "banana and some oats. Remember to drink enough water."
    ),
    "D3": (
        "Hey, I just got a PS5, and I'm loving it. What games are you playing on PS5 right now? I'm "
        "really into action-adventure and RPGs. The DualSense controller's haptics and adaptive "
        "triggers feel amazing. The load times are so much faster with the SSD. Do you have PS Plus? "
        "We could play online together. I'm stuck on this boss fight. Any tips? I usually play with a "
        "headset so I can hear footsteps. Is this game on sale in the PS Store? I'm waiting for a "
        "discount. Want to team up online this weekend?"
    ),
    "T1": (
        "Hi, I'm planning a trip to Japan. I'm applying for a tourist visa to Japan. What documents "
        "do I need for the application? Do I need to book the hotel before I apply? How long does the "
        "visa process usually take? At the border, the officer asks: Is this for business or "
        "pleasure? I'm here for sightseeing, and I'll stay for ten days. I'm staying at this hotel. "
        "Here's my booking confirmation. I have a return ticket back to Shanghai. Could you fill in "
        "the arrival card for me? Where do I collect my luggage?"
    ),
    "T2": (
        "Good morning. I'd like to check in for my flight to Tokyo. I'd like a window seat, please. "
        "Could I have an aisle seat if it's available? I have one bag to check and one carry-on. Is "
        "this bag okay as carry-on? How much is the extra baggage fee? Which gate does the flight "
        "board from? What time does boarding start? Is the flight on time? At security, I ask: Do I "
        "need to take out my laptop at security? Then I walk to the gate and wait for boarding."
    ),
    "T3": (
        "Excuse me, taxi! Could you take me to this address? How long does it take to get to the "
        "airport? How much is the fare to the airport? Could you use the meter, please? Please drop "
        "me off at the main entrance. Can I pay by card? Later, I take the subway. Which line goes to "
        "the city center? Do I need to transfer? Where can I buy a subway ticket? How many stops is "
        "it to the museum? Thank you."
    ),
    "T4": (
        "Hi, I'd like to book a round-trip ticket to Tokyo. How much is a one-way ticket? Is there a "
        "direct train, or do I need to transfer? I'd like two tickets for the afternoon train. Can I "
        "choose my seat when booking online? Can I change the date on this ticket? Is there a refund "
        "if I cancel? Are tickets available for Saturday? I'd also like to book a ticket for the "
        "museum. Do I need to print the ticket, or can I show it on my phone? Thanks."
    ),
    "T5": (
        "Good afternoon. I have a reservation under the name Alex. I'd like to check in, please. Is "
        "breakfast included? What time is breakfast served? Could I have a room with a city view? "
        "What's the Wi-Fi password? Later, the air conditioning isn't working in my room. Could you "
        "send someone up to fix it? Thanks. Could I get a late checkout tomorrow? On the last day, "
        "I'd like to check out. Here's my key card."
    ),
    "T6": (
        "Good evening. Could I see the menu, please? What do you recommend? What's in this dish? I'll "
        "have this one, no onions, please. Could I get this without spicy sauce? Could we get some "
        "more water, please? Could we get the bill, please? Can we pay separately? Could I get this "
        "to go? Everything was delicious, thank you."
    ),
    "T7": (
        "Hi, how much is this? Is there a discount if I buy two? That's a bit expensive. Can you do a "
        "better price? What's your best price? I saw the same thing cheaper at another shop. I'll "
        "take it if you can make it twenty dollars. Okay, deal. I'll pay in cash. Could I get a "
        "receipt? Also, can I try it on? Do you have this in a different size? Thanks a lot."
    ),
    "O1": (
        "Hi, thanks for taking the time to talk with us today. We're trying to understand how people "
        "use Magic Cut. How have you been using the product lately? Could you walk me through the "
        "last time you used it? What were you trying to get done? What's the most frustrating part "
        "for you? What did you do when that happened? How often does this happen? What would make "
        "this easier for you? That's really helpful feedback. Anything else you'd like to add? We'll "
        "share this with the team and keep you posted."
    ),
    "O2": (
        "Hi, thanks for reporting this. Could you tell me what happened? Which version of the app are "
        "you on? Could you send us a screenshot or a screen recording? I've reproduced the issue on "
        "my side. It's a known issue, and we're working on a fix. We plan to fix it in the next "
        "release. As a workaround, you can try exporting the video again with a shorter file name. I "
        "totally understand how frustrating that is. I'll keep you updated on the progress. Thanks "
        "for your patience and feedback."
    ),
    "O3": (
        "Hi, this is Alex from Magic Cut. I'm calling to follow up on your recent experience. How "
        "satisfied are you with the product so far? On a scale of one to ten, how likely are you to "
        "recommend it? What's the main reason for that score? Is there anything we could do better? "
        "Have you tried our new feature? Would you be open to renewing your plan? We have a discount "
        "for renewing this month. Would you be willing to recommend us to a friend? Thanks again for "
        "your support. Have a great day."
    ),
    "L1": (
        "Excuse me, where can I find the vegetables? I'm looking for broccoli. Are these apples sold "
        "by weight or by piece? Could I get half a kilo of tomatoes? Are these tomatoes fresh? Which "
        "vegetables are in season right now? Do you have any organic vegetables? Could you put it in "
        "a separate bag, please? Where are the shopping baskets? And where's the checkout counter? "
        "Thanks for your help."
    ),
    "L2": (
        "Hi, I'd like a bubble tea, please. What size is this? Could I get it with less sugar? No "
        "ice, please. What toppings do you have? I'll take pearls and pudding. Do you have any "
        "sugar-free drinks? Could I get an iced americano, please? Is this drink hot or cold? Can I "
        "pay by mobile? Great, thank you."
    ),
    "L3": (
        "Hi, where can I find rice and noodles? Do you have whole-wheat bread? Is this milk low-fat "
        "or full-fat? I'm trying to eat a bit healthier. How much is this chicken breast per kilo? Is "
        "this meat fresh today? What's the expiration date on this? Could I get a dozen eggs, please? "
        "Do you have any frozen vegetables? Could I get a bag, please? Thanks."
    ),
    "G3": (
        "Hi team, quick heads-up about tomorrow's release. I'm writing to follow up on our last "
        "conversation about the export issue. Please find the updated document attached. Could you "
        "confirm receipt of this email? Just a gentle reminder about the deadline on Friday. Let me "
        "know if you have any questions. Looping in Alex from the design team. Sorry for the late "
        "reply — I was out of office. I'll get back to you by end of day. Thanks for the quick "
        "turnaround."
    ),
    "G4": (
        "Hi everyone, can everyone hear me okay? Great. Let's wait a couple of minutes for the others "
        "to join. Sorry, I was on mute. You're breaking up a bit. Could you repeat that? I'll share "
        "my screen now. Does that time work across time zones? My time zone is GMT plus eight. Could "
        "you put that in the chat? Let's take the rest offline. I'll send out the meeting notes right "
        "after."
    ),
    "G5": (
        "Hey, how was your weekend? Not bad — I finally got some rest. How's the new project going? "
        "Same as usual, busy but good. Do you want to grab a coffee sometime? Have you tried the new "
        "place downstairs? I'm more of a tea person, actually. Nice to meet you — I've heard a lot "
        "about you. Let me introduce you to the team. Anyway, I should get back to work. Catch you "
        "later."
    ),
    "S4": (
        "Hey, could you take a look at my PR when you have a moment? Thanks. This looks good to me "
        "overall. Nit: we could rename this variable for clarity. Could we add a test case for this "
        "edge case? Any reason you chose this approach over the simpler one? I'd suggest extracting "
        "this into a helper function. This could cause a memory leak if the listener isn't removed. "
        "Looks good — approving. Requesting changes for the error handling part. Let's not block the "
        "release on this — we can follow up."
    ),
    "S5": (
        "Thanks for joining. Let me walk you through the high-level design. The system has three main "
        "components: the client, the API gateway and the processing service. How does it scale if the "
        "traffic doubles? How do we keep the data consistent across services? What happens if this "
        "service goes down? We can add a cache layer in front of the database. That's a valid "
        "concern. Let me address it. We chose this trade-off to ship faster. Let's write down the "
        "open questions and follow up. I'll update the design doc with your feedback."
    ),
    "S6": (
        "Okay, let's plan the next sprint. This task should take about two days. Let's break it down "
        "into smaller tasks. There's some uncertainty around the third-party API. We have a buffer of "
        "one day for testing. What's the critical path here? Can we parallelize these two tasks? Now, "
        "for the retrospective: let's review what went well and what didn't. The main bottleneck was "
        "the review process. What can we improve next sprint? Let's assign owners and deadlines for "
        "each action item."
    ),
    "S7": (
        "Hi everyone, thanks for coming. Today I'll talk about how we optimized batch export in Magic "
        "Cut. Here's the agenda for the next twenty minutes. First, some background on the problem. "
        "As you can see on this slide, export used to block the UI. Let me show you a quick demo. "
        "This is how it works under the hood. Any questions so far? That's a great question. Let me "
        "clarify. I don't have the number off the top of my head, but I can follow up. Thanks for "
        "your time — slides will be shared afterwards."
    ),
    "A3": (
        "Let's work on the prompt for the highlight agent. Let's refine the prompt to make the output "
        "more consistent. We should give the model a clear role and constraints. Let's add a few "
        "examples to the prompt. The context window is getting too long. Can we summarize the history "
        "before sending it to the model? The agent needs to call the search tool first. What happens "
        "if the tool call fails? We should add a retry and a fallback response. Let's log the prompt "
        "version with each request. The output format isn't stable — let's use JSON mode."
    ),
    "A4": (
        "We're building a knowledge base for our support team. We split the documents into small "
        "chunks before indexing. Each chunk is converted into an embedding vector. The retriever "
        "returns the top five relevant chunks. The answer should cite the source documents. What if "
        "the retrieval misses the right document? We can add a keyword search as a fallback. The "
        "model sometimes makes things up when the context is missing. We should check whether the "
        "answer is grounded in the retrieved text. How do we keep the knowledge base up to date? "
        "Let's evaluate retrieval quality separately from generation."
    ),
    "A5": (
        "Let's talk about serving the model. We're serving the model behind an API gateway. The p95 "
        "latency is around 800 milliseconds. Can we batch requests to improve throughput? Let's cache "
        "common requests to save cost. We can use a smaller quantized model for simple tasks. The GPU "
        "is only at 30 percent utilization. We need a fallback when the model service times out. "
        "Let's roll it out to five percent of traffic first. We should monitor error rate and latency "
        "after release. Can we autoscale the inference workers?"
    ),
    "A6": (
        "Before we launch the AI feature, let's review safety and compliance. We should set clear "
        "expectations about what the AI can do. Users should always know when they're talking to an "
        "AI. Let's add a human review step before publishing. We need to filter out unsafe or "
        "sensitive content. Personal data shouldn't be sent to third-party models. We should "
        "anonymize user data before using it for training. What's our policy on user feedback and "
        "corrections? We need to log AI decisions for auditing. Let's add a disclaimer to "
        "AI-generated content. If the model is unsure, it should ask the user to confirm."
    ),
    "H3": (
        "Okay, let's start the hardware design review. Let's go through the schematic page by page. "
        "This pin should be pulled up to 3.3 volts. Do we need an ESD protection diode here? The PCB "
        "needs more spacing around the antenna. Can we move the connector closer to the edge? Let's "
        "check the thermal design for the power chip. The enclosure doesn't leave enough room for the "
        "speaker. Please run a DFM check before we release the board. Did we update the BOM with the "
        "new part? Let's add test points for the main signals."
    ),
    "H4": (
        "Let's talk about testing and certification. Let's write a test plan for the new board. We "
        "need to run a burn-in test for 48 hours. How many samples do we need for the drop test? The "
        "device failed the EMC test. We need to pass CE and FCC certification before launch. What's "
        "the status of the safety certification? Let's check the test report from the lab. The "
        "temperature test showed some issues at 60 degrees. We should fix the issue and re-test. Can "
        "we get the certificate before the end of the quarter?"
    ),
    "H5": (
        "Let's review the cost of the new board. Can you send us the updated BOM with unit prices? "
        "The main chip accounts for 40 percent of the cost. Do we have a second source for this "
        "component? Can we replace this part with a cheaper alternative? We need to check if the "
        "alternative is pin-compatible. What's the MOQ for this component? The lead time is twelve "
        "weeks for this part. Can you give us a volume discount for 10k units? Let's target a five "
        "percent cost reduction this quarter. Please update the cost sheet after the change."
    ),
    "H6": (
        "Let's talk about the pilot run. When can we start the pilot production run? The first-pass "
        "yield was only 85 percent. What are the top three defect types? We need a fixture for the "
        "functional test. Please check the process instructions for this step. The soldering "
        "temperature is too high. Can we improve the yield by changing the stencil design? We need to "
        "do a small batch of 100 units first. Let's review the pilot run report together. Once the "
        "yield is stable, we'll move to mass production."
    ),
}

# Three short-answer comprehension questions per module's listening script.
QUIZZES: dict[str, list[dict[str, str]]] = {
    "G1": [
        {"q": "How many years of experience does Alex have?", "a": "About six years."},
        {"q": "What product does he work on, and what is it for?", "a": "Magic Cut, a desktop video editor for short dramas and ad creatives."},
        {"q": "What else does he do besides the client?", "a": "He writes supporting Go and PHP services and works on AI features like video generation and speech-to-text."},
    ],
    "G2": [
        {"q": "What is the speaker working on now?", "a": "Batch export for Magic Cut, after finishing the timeline refactor."},
        {"q": "What is blocking the speaker?", "a": "The Windows file lock issue; he is waiting for the native team to reply."},
        {"q": "What will they discuss offline?", "a": "The memory issue when previewing hundreds of clips."},
    ],
    "S1": [
        {"q": "What feature is being discussed?", "a": "Batch export for multiple episodes."},
        {"q": "What does the speaker want clarified about one-click batch?", "a": "Whether it means exporting all episodes with the same template."},
        {"q": "What will the speaker do after the meeting?", "a": "Write up the open questions and share them with the team."},
    ],
    "S2": [
        {"q": "What is the downside of running export in a separate process?", "a": "It adds IPC overhead."},
        {"q": "Why might a web version not fit here?", "a": "It can't access local files as freely."},
        {"q": "What is the main risk of the current plan?", "a": "Memory pressure during large exports."},
    ],
    "S3": [
        {"q": "What triggers the export failure?", "a": "File names containing Chinese characters."},
        {"q": "What was the root cause?", "a": "A file lock left by the download task."},
        {"q": "How can the team still hit the release date?", "a": "By dropping the new preset feature."},
    ],
    "A1": [
        {"q": "On what kind of scenes does the highlight model break down?", "a": "Fast cuts and action scenes."},
        {"q": "How accurate was the model on highlights in the tests?", "a": "About eighty percent."},
        {"q": "What is suggested for simple cuts?", "a": "A rule-based approach might be enough."},
    ],
    "A2": [
        {"q": "What are the two main metrics?", "a": "Accuracy and response time."},
        {"q": "How many labeled examples are needed?", "a": "At least two thousand."},
        {"q": "What is the cost per thousand calls?", "a": "About three dollars."},
    ],
    "H1": [
        {"q": "What is the maximum power consumption?", "a": "Under five watts."},
        {"q": "What interfaces must the device support?", "a": "USB-C and Bluetooth."},
        {"q": "When is the sample needed?", "a": "By January tenth."},
    ],
    "H2": [
        {"q": "How many units failed, and which test did they fail?", "a": "Twelve units failed the power-on test, about three percent of the batch."},
        {"q": "What report is requested, and by when?", "a": "An 8D report by Friday."},
        {"q": "What happens to the shipment?", "a": "It is held until the issue is resolved."},
    ],
    "N1": [
        {"q": "What discount is offered for committing to five thousand units a year?", "a": "Five percent."},
        {"q": "What alternative to cutting the price is suggested?", "a": "Adding free training for the team."},
        {"q": "How long is the offer valid?", "a": "Until the end of the month."},
    ],
    "N2": [
        {"q": "What is the standard lead time, and how short can it be?", "a": "Eight weeks standard, or six weeks if expedited."},
        {"q": "What deposit is needed for a first order?", "a": "Thirty percent upfront."},
        {"q": "What benefit comes from paying fifty percent upfront?", "a": "The price is held for six months."},
    ],
    "N3": [
        {"q": "Which clause is causing concern?", "a": "Clause seven, the limitation of liability."},
        {"q": "What change does the speaker propose?", "a": "Cap liability at the contract value."},
        {"q": "Why is the definition of delivery a deal-breaker?", "a": "If it means when the goods leave the factory rather than when they arrive at the warehouse."},
    ],
    "N4": [
        {"q": "What do they get in exchange for a five percent discount?", "a": "A two-year warranty."},
        {"q": "Which item is still open?", "a": "The training plan."},
        {"q": "When will the summary be sent?", "a": "By end of day."},
    ],


    "D1": [
        {"q": "What is the speaker training today?", "a": "Push day — bench press first."},
        {"q": "How many sets and reps does the speaker usually do?", "a": "Four sets of eight to ten reps."},
        {"q": "What is the speaker still working on?", "a": "His first pull-up (doing assisted ones)."},
    ],
    "D2": [
        {"q": "What does the speaker have after training?", "a": "A protein shake."},
        {"q": "What foods does the speaker eat for protein?", "a": "Chicken, eggs and tofu."},
        {"q": "What does the speaker need when bulking?", "a": "A calorie surplus."},
    ],
    "D3": [
        {"q": "What controller features does the speaker praise?", "a": "The DualSense's haptics and adaptive triggers."},
        {"q": "What does the speaker need to play online together?", "a": "PS Plus."},
        {"q": "What does the speaker ask about the game?", "a": "Whether it is on sale in the PS Store."},
    ],
    "T1": [
        {"q": "Where is the speaker going?", "a": "Japan."},
        {"q": "What does the speaker ask about the hotel?", "a": "Whether he needs to book it before applying."},
        {"q": "How long will the speaker stay?", "a": "Ten days."},
    ],
    "T2": [
        {"q": "What seat does the speaker ask for first?", "a": "A window seat, and an aisle seat if available."},
        {"q": "How many bags does the speaker have?", "a": "One checked bag and one carry-on."},
        {"q": "What does the speaker ask at security?", "a": "Whether to take out the laptop."},
    ],
    "T3": [
        {"q": "What does the speaker ask the driver to use?", "a": "The meter."},
        {"q": "How does the speaker want to pay?", "a": "By card."},
        {"q": "What does the speaker ask about the museum?", "a": "How many stops it is to the museum."},
    ],
    "T4": [
        {"q": "What ticket does the speaker want to book first?", "a": "A round-trip ticket to Tokyo."},
        {"q": "How many tickets for the afternoon train?", "a": "Two."},
        {"q": "What does the speaker ask about the museum ticket?", "a": "Whether to print it or show it on the phone."},
    ],
    "T5": [
        {"q": "What name is the reservation under?", "a": "Alex."},
        {"q": "What is the problem with the room?", "a": "The air conditioning isn't working."},
        {"q": "What does the speaker ask for on the last day?", "a": "A late checkout (and then checks out)."},
    ],
    "T6": [
        {"q": "What does the speaker ask about the dish?", "a": "What's in it, and whether it can be without onions or spicy sauce."},
        {"q": "How do they want to pay?", "a": "Separately."},
        {"q": "What does the speaker want to do with the food?", "a": "Get it to go."},
    ],
    "T7": [
        {"q": "Why does the speaker ask for a lower price?", "a": "It's a bit expensive and the same thing is cheaper at another shop."},
        {"q": "At what price will the speaker take it?", "a": "Twenty dollars."},
        {"q": "How will the speaker pay?", "a": "In cash."},
    ],
    "O1": [
        {"q": "What does the interviewer ask the user to walk through?", "a": "The last time they used the product."},
        {"q": "What does the interviewer ask after the user describes a problem?", "a": "What they did when it happened and how often it happens."},
        {"q": "What does the interviewer promise?", "a": "To share the feedback with the team and keep the user posted."},
    ],
    "O2": [
        {"q": "What does the support person ask the user to send?", "a": "A screenshot or a screen recording."},
        {"q": "When will the issue be fixed?", "a": "In the next release."},
        {"q": "What workaround is suggested?", "a": "Exporting again with a shorter file name."},
    ],
    "O3": [
        {"q": "Why is Alex calling?", "a": "To follow up on the user's recent experience."},
        {"q": "What does Alex offer for renewing this month?", "a": "A discount."},
        {"q": "What does Alex ask at the end?", "a": "Whether the user would recommend Magic Cut to a friend."},
    ],
    "L1": [
        {"q": "What vegetable is the speaker looking for?", "a": "Broccoli."},
        {"q": "How many tomatoes does the speaker want?", "a": "Half a kilo."},
        {"q": "What does the speaker ask about the tomatoes?", "a": "Whether they are fresh."},
    ],
    "L2": [
        {"q": "How does the speaker want the bubble tea?", "a": "With less sugar and no ice."},
        {"q": "What toppings does the speaker choose?", "a": "Pearls and pudding."},
        {"q": "How does the speaker want to pay?", "a": "By mobile."},
    ],
    "L3": [
        {"q": "Why does the speaker ask about low-fat or full-fat milk?", "a": "Because they are trying to eat a bit healthier."},
        {"q": "What does the speaker ask about the meat?", "a": "Whether it is fresh today, and the expiration date."},
        {"q": "How many eggs does the speaker want?", "a": "A dozen."},
    ],

    "G3": [
        {"q": "What is the email following up on?", "a": "The last conversation about the export issue."},
        {"q": "What is attached to the email?", "a": "The updated document."},
        {"q": "Why does the writer apologize?", "a": "For the late reply — they were out of office."},
    ],
    "G4": [
        {"q": "What does the speaker ask when someone is breaking up?", "a": "To repeat what they said."},
        {"q": "What is the speaker's time zone?", "a": "GMT plus eight."},
        {"q": "What will the speaker do right after the meeting?", "a": "Send out the meeting notes."},
    ],
    "G5": [
        {"q": "How was the speaker's weekend?", "a": "Not bad — they finally got some rest."},
        {"q": "What drink does the speaker prefer?", "a": "Tea."},
        {"q": "Why does the speaker end the chat?", "a": "They should get back to work."},
    ],
    "S4": [
        {"q": "What small suggestion does the reviewer make?", "a": "Renaming a variable for clarity (a nit)."},
        {"q": "What potential problem does the reviewer point out?", "a": "A memory leak if the listener isn't removed."},
        {"q": "What do they decide about the release?", "a": "Not to block the release; follow up later."},
    ],
    "S5": [
        {"q": "How many main components does the system have?", "a": "Three: the client, the API gateway and the processing service."},
        {"q": "What does the speaker suggest adding in front of the database?", "a": "A cache layer."},
        {"q": "What will the speaker do with the feedback?", "a": "Update the design doc."},
    ],
    "S6": [
        {"q": "How long should the task take?", "a": "About two days."},
        {"q": "What is the uncertainty about?", "a": "The third-party API."},
        {"q": "What was the main bottleneck in the retrospective?", "a": "The review process."},
    ],
    "S7": [
        {"q": "What is the talk about?", "a": "How they optimized batch export in Magic Cut."},
        {"q": "What used to happen before the optimization?", "a": "Export used to block the UI."},
        {"q": "What will happen to the slides?", "a": "They will be shared afterwards."},
    ],
    "A3": [
        {"q": "What should be added to the prompt to make output more consistent?", "a": "A clear role, constraints and a few examples."},
        {"q": "What is the issue with the context window?", "a": "It is getting too long; they should summarize history first."},
        {"q": "What is suggested for unstable output format?", "a": "Use JSON mode."},
    ],
    "A4": [
        {"q": "What happens to each chunk before indexing?", "a": "It is converted into an embedding vector."},
        {"q": "What is the fallback if retrieval misses the right document?", "a": "Keyword search."},
        {"q": "What should the answer cite?", "a": "The source documents."},
    ],
    "A5": [
        {"q": "What is the p95 latency?", "a": "Around 800 milliseconds."},
        {"q": "What is suggested for simple tasks?", "a": "A smaller quantized model."},
        {"q": "How will they roll out the change?", "a": "To five percent of traffic first."},
    ],
    "A6": [
        {"q": "What should users always know?", "a": "When they are talking to an AI."},
        {"q": "What should happen to personal data before training?", "a": "It should be anonymized and not sent to third-party models."},
        {"q": "What should the model do if it is unsure?", "a": "Ask the user to confirm."},
    ],
    "H3": [
        {"q": "What should the pin be pulled up to?", "a": "3.3 volts."},
        {"q": "What issue does the enclosure have?", "a": "It doesn't leave enough room for the speaker."},
        {"q": "What check should be run before releasing the board?", "a": "A DFM check."},
    ],
    "H4": [
        {"q": "How long is the burn-in test?", "a": "48 hours."},
        {"q": "Which certification is needed before launch?", "a": "CE and FCC."},
        {"q": "What issue did the temperature test show?", "a": "Issues at 60 degrees."},
    ],
    "H5": [
        {"q": "What share of the cost does the main chip take?", "a": "40 percent."},
        {"q": "What must be checked before using the alternative part?", "a": "Whether it is pin-compatible."},
        {"q": "What is the cost reduction target?", "a": "Five percent this quarter."},
    ],
    "H6": [
        {"q": "What was the first-pass yield?", "a": "Only 85 percent."},
        {"q": "What is needed for the functional test?", "a": "A fixture."},
        {"q": "When will they move to mass production?", "a": "Once the yield is stable."},
    ],
}
