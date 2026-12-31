# Note for your IT lead

*One page. Change the parts in [brackets] before you send it.*

We want to run a small server that lets [names of two or three pilot users] ask Claude questions about dealership numbers. This is what it can and cannot reach.

**What it is.** A program on [where it runs] that gives Claude a short, fixed list of actions: list our defined metrics, describe one, get the number for one, and note a question we have no definition for. It writes the database queries itself from definitions we approve.

**What it can reach**

- One database, [name], with a read-only login
- Only the views we name. It cannot open the underlying tables.
- Only the rows for the person asking. The database enforces this.

**What it cannot do**

- Change, add or delete anything in the DMS, the CRM or the warehouse
- Email, text or contact a customer
- Run SQL for most users. [Name], if anyone, has a separate read-only login for that.

**What leaves our network.** The question and the numbers returned go to Claude so it can write the answer. The views leave out customer names, phone numbers, emails and Social Security numbers. [Confirm which Claude plan you use and its data retention and training terms.]

**What is recorded.** Every question, who asked, when, and whether it was answered or refused. The server can add to this log but not change it.

**What we need from you**

1. A read-only database login that can open only the views we list
2. A place to run the server that managers cannot log in to
3. Sign-in through [Microsoft Entra, Google or Okta], so the server knows who is asking
4. A limit on query time and on warehouse spend
5. Someone who can switch it off
