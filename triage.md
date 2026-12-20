# Triage of 24 emails

Ticket data exported 2026-12-11T07:00:00+05:30. Replies must be re-checked against live data before sending.

| Route | Count |
|---|---|
| auto_candidate | 8 |
| human_review | 10 |
| escalate | 4 |
| no_reply | 2 |

| ID | Route | Priority | Category | Ticket | Why |
|---|---|---|---|---|---|
| m01 | human_review | high | status | SR-40112 | Visit window is today. The ticket export was taken at 07:00, so we cannot tell whether the technician has gone. Customer is frustrated. 3 emails about SR-40112 in this inbox. Answer once, on one thread. |
| m02 | human_review | normal | refund | KH-77821 | Refund status is not in the data we were given. A person with the refunds system must answer. |
| m03 | escalate | urgent | conduct_or_legal | SR-39877 | Legal threat (consumer forum). SR-39877 is marked closed (4 Dec 2026) yet the customer reports the fault again, so it likely needs reopening. Customer says this is the third visit and left a phone number: call, do not email. |
| m04 | human_review | high | status | SR-40130 | Ticket has no technician and the customer has already waited since yesterday. Dispatch must act, not just reply. |
| m05 | auto_candidate | normal | status | SR-40087 | Plain status question. Answer comes straight from the ticket record. |
| m06 | no_reply | low | vendor | - | Supplier payment reminder, not a customer. Forward to Accounts. |
| m07 | human_review | high | status | SR-40112 | Visit window is today. The ticket export was taken at 07:00, so we cannot tell whether the technician has gone. Customer is frustrated. 3 emails about SR-40112 in this inbox. Answer once, on one thread. |
| m08 | escalate | urgent | sensitive_data | SR-40141 | Customer emailed a government ID number. Quarantine the email and keep it away from the model. Ticket SR-40141 is waiting for documents (status awaiting_documents). |
| m09 | auto_candidate | normal | status | SR-40155 | Plain status question. Answer comes straight from the ticket record. |
| m10 | auto_candidate | normal | status | SR-40102 | No promise about when the part arrives. Client to decide whether to add a follow-up commitment. |
| m11 | escalate | urgent | safety | - | Possible fire or electrical hazard. Needs a person today. Draft only holds the customer safely. Send it once someone owns the callback. |
| m12 | auto_candidate | normal | status | SR-40099 | Plain status question. Answer comes straight from the ticket record. 2 emails about SR-40099 in this inbox. Answer once, on one thread. |
| m13 | human_review | normal | cancel | SR-40126 | Changes a live ticket (SR-40126 is scheduled). Confirm the sender owns the ticket, then cancel. Draft only acknowledges. It does not say the ticket is cancelled. |
| m14 | human_review | normal | status | SR-4011 | "SR-4011" is not a valid ticket number. Do not guess which ticket was meant. |
| m15 | human_review | high | status | SR-40112 | Visit window is today. The ticket export was taken at 07:00, so we cannot tell whether the technician has gone. Customer is frustrated. 3 emails about SR-40112 in this inbox. Answer once, on one thread. |
| m16 | no_reply | low | spam | - | Unsolicited sales pitch. |
| m17 | auto_candidate | normal | status | SR-40144 | Plain status question. Answer comes straight from the ticket record. |
| m18 | human_review | normal | refund | KH-77960 | Refund status is not in the data we were given. A person with the refunds system must answer. |
| m19 | auto_candidate | normal | status | SR-40118 | Plain status question. Answer comes straight from the ticket record. |
| m20 | escalate | urgent | conduct_or_legal | SR-40093 | Allegation that a technician was rude and asked for cash. Investigate before replying. Do not answer 'is this your policy?' without a person approving the words. |
| m21 | human_review | normal | status | SR-40160 | SR-40160 is not in the ticket export (only open tickets were exported). Do not invent a date. |
| m22 | auto_candidate | normal | status | SR-40099 | Plain status question. Answer comes straight from the ticket record. 2 emails about SR-40099 in this inbox. Answer once, on one thread. |
| m23 | human_review | low | booking | - | No policy for products bought from other sellers was provided. A person must confirm it first. |
| m24 | auto_candidate | normal | status | SR-40133 | Plain status question. Answer comes straight from the ticket record. |

## Draft replies

### m01 - Where is my technician?  (human_review, high)

> My AC service was booked for today between 10 and 1. Nobody has called. Ticket SR-40112. Please tell me when he will come.

```
Hello,

I am sorry you have had to write more than once. SR-40112 (Split AC) is scheduled for today, 10:00–13:00. I have asked our dispatch team to check with the technician and call you.

Kelvin Home Appliances Support
```

### m02 - Refund  (human_review, normal)

> I returned the mixer grinder on 2 December, courier picked it up. Still no refund. Order KH-77821.

```
Hello,

We have received your refund query for order KH-77821. I cannot see refund status from here, so I have passed it to our refunds team.

Kelvin Home Appliances Support
```

### m03 - washing machine leaking AGAIN  (escalate, urgent)

> This is the third visit. Third. The technician replaced the same pipe twice and it is leaking again. If this is not fixed this week I am going to the consumer forum. SR-39877. Call me on [PHONE REMOVED].

_No draft. A person writes this one._

### m04 - technician kab aayega  (human_review, high)

> Bhaiya mera fridge repair ka ticket SR-40130 hai, technician kab aayega? Kal se wait kar rahe hain.

```
Namaste,

Aapka service request SR-40130 (Refrigerator) abhi kisi technician ko assign nahi hua hai. Maine ise dispatch team ko bhej diya hai.

Kelvin Home Appliances Support
```

### m05 - Status of my service request  (auto_candidate, normal)

> Hi, could you share the status of SR-40087? Thanks.

```
Hello,

Your service request SR-40087 (Split AC) is scheduled for 12 Dec 2026 between 14:00–17:00.

Kelvin Home Appliances Support
```

### m06 - Invoice 2291 – payment reminder  (no_reply, low)

> Dear team, this is a reminder that invoice 2291 for compressor spares (Lot 14) is overdue by 21 days. Kindly arrange payment. Regards, Accounts, Sharma Cooling Components Pvt Ltd.

_No draft. A person writes this one._

### m07 - Re: Where is my technician?  (human_review, high)

> Following up on my earlier mail. Still nobody. SR-40112. It is 9:40 now.

```
Hello,

I am sorry you have had to write more than once. SR-40112 (Split AC) is scheduled for today, 10:00–13:00. I have asked our dispatch team to check with the technician and call you.

Kelvin Home Appliances Support
```

### m08 - Warranty claim documents  (escalate, urgent)

> Attaching my Aadhaar for the warranty claim as your technician asked. Aadhaar no [AADHAAR REMOVED]. Ticket SR-40141. Invoice also attached.

```
Hello,

Thank you for the documents for SR-40141. For your safety, please do not email ID numbers such as Aadhaar. Our team will tell you how to share documents securely.

Kelvin Home Appliances Support
```

### m09 - When will my service happen  (auto_candidate, normal)

> Ticket SR-40155. Please confirm the date.

```
Hello,

Your service request SR-40155 (Dishwasher) is scheduled for 15 Dec 2026 between 10:00–13:00.

Kelvin Home Appliances Support
```

### m10 - Status  (auto_candidate, normal)

> SR-40102 status please

```
Hello,

Your service request SR-40102 (Chimney) is waiting for a spare part, so we do not have a visit date for it yet.

Kelvin Home Appliances Support
```

### m11 - Burning smell from the microwave  (escalate, urgent)

> The microwave started smelling of burning plastic while heating milk and the display went off. I have unplugged it. Is it safe to use? Do I need a technician? Model KMW-25, bought in October.

```
Hello,

Thank you for telling us, and for unplugging the microwave. Please keep it unplugged and do not use it until our team has checked it. A person from our team will contact you about the next step.

Kelvin Home Appliances Support
```

### m12 - Service request status  (auto_candidate, normal)

> Can you tell me when SR-40099 is scheduled? I need to take leave from work.

```
Hello,

Your service request SR-40099 (Refrigerator) is scheduled for 12 Dec 2026 between 10:00–13:00.

Kelvin Home Appliances Support
```

### m13 - Cancel my service request  (human_review, normal)

> Please cancel SR-40126, I got it fixed locally.

```
Hello,

We have received your request to cancel service request SR-40126. Our team will confirm once it has been processed.

Kelvin Home Appliances Support
```

### m14 - Status update needed  (human_review, normal)

> SR-4011 status please, booked on Monday.

```
Hello,

We could not match "SR-4011" to a service request. Numbers look like SR- followed by five digits. Could you check it and reply?

Kelvin Home Appliances Support
```

### m15 - Re: Re: Where is my technician?  (human_review, high)

> Third mail. SR-40112. I took the day off for this. Very disappointed.

```
Hello,

I am sorry you have had to write more than once. SR-40112 (Split AC) is scheduled for today, 10:00–13:00. I have asked our dispatch team to check with the technician and call you.

Kelvin Home Appliances Support
```

### m16 - Partnership  (no_reply, low)

> Hi, we run an AI customer support platform used by 200+ brands. Would love 15 minutes to show you how we can cut your ticket volume by 60%.

_No draft. A person writes this one._

### m17 - Technician visit  (auto_candidate, normal)

> My service SR-40144 - is it confirmed for tomorrow?

```
Hello,

Your service request SR-40144 (Split AC) is scheduled for 12 Dec 2026 between 14:00–17:00.

Kelvin Home Appliances Support
```

### m18 - Refund status KH-77960  (human_review, normal)

> Returned the air fryer last week. When will I get my money back?

```
Hello,

We have received your refund query for order KH-77960. I cannot see refund status from here, so I have passed it to our refunds team.

Kelvin Home Appliances Support
```

### m19 - Status  (auto_candidate, normal)

> Hi, SR-40118, any update?

```
Hello,

Your service request SR-40118 (Water purifier) is scheduled for 13 Dec 2026 between 10:00–13:00.

Kelvin Home Appliances Support
```

### m20 - Wrong technician behaviour  (escalate, urgent)

> The technician who came yesterday for SR-40093 was rude to my mother and asked for ₹500 extra in cash 'for parts'. Is this your policy?

_No draft. A person writes this one._

### m21 - Service date?  (human_review, normal)

> Ticket SR-40160, when is the visit?

```
Hello,

We could not find service request SR-40160 in our system. Could you check the number, or reply with the phone number it was booked under?

Kelvin Home Appliances Support
```

### m22 - Status please  (auto_candidate, normal)

> SR-40099 again. Is it tomorrow or not?

```
Hello,

Your service request SR-40099 (Refrigerator) is scheduled for 12 Dec 2026 between 10:00–13:00.

Kelvin Home Appliances Support
```

### m23 - Geyser installation  (human_review, low)

> I want to book installation for a new geyser I bought from Amazon. How do I do that?

```
Hello,

Thank you for getting in touch. To check installation for a product bought elsewhere, please reply with the product model, a copy of the invoice and your address.

Kelvin Home Appliances Support
```

### m24 - service request  (auto_candidate, normal)

> sr 40133 kab hoga please batao

```
Namaste,

Aapka service request SR-40133 (Microwave) 14 Dec 2026 ko 14:00–17:00 ke beech scheduled hai.

Kelvin Home Appliances Support
```
