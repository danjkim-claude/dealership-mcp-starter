# Rights checklist

Go through this before anyone outside your build team uses the server.

**Where the rule lives**

- [ ] Rights are enforced by the database. Nothing depends on what the prompt says.
- [ ] One function decides who is asking and what they may see. Every tool uses it.
- [ ] If the server does not know who is asking, it returns no rows.
- [ ] The person's name comes from sign-in. It is never something Claude passes in.

**Logins**

- [ ] The server's login is read-only and can open only the secure views.
- [ ] Views are granted one at a time, by name. No "all tables in schema".
- [ ] Nobody can write SQL on the shared login.
- [ ] Each person who can write SQL has their own database login, limited to the same rows.
- [ ] Managers cannot read the server's files or passwords.

**People**

- [ ] Payroll and other sensitive numbers have their own permission.
- [ ] Employee and customer identifiers are left out of any view that does not need them.
- [ ] Someone owns the list of people, and removes leavers the same day.

**Proof**

- [ ] The two-person test passes: same question, different rows, both in the audit log.
- [ ] Someone tried to talk past it and failed.
- [ ] Both are run again after every change to the server, the views or the list of people.
