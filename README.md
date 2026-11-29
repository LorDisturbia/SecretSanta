# 🎅 Secret Santa Generator

Ho, ho, ho! It's that time of the year already. Your friends have been possessed by the Christmas spirit and they tasked you, the guy who "is good with computers", to generate some Secret Santa pairings.

Look no further! This simple script will help you set everything up.

## 🎁 What does this script do?

Given a list of participants, it assigns to each participant another one to which they must give a Christmas gift.

Then, it sends an email to each participant, letting them know who they were assigned.

> 📧 The email message is hardcoded in `secretSanta.py`. You can personalize it by changing it directly there.

## 🧑‍💻 Usage

First, clone this repository with:

```sh
git clone https://github.com/LorDisturbia/SecretSanta
```

Then, you need to configure the following files:

- `participants.txt`, a CSV list of users with their email addresses
- `secrets.json`, a gmail username and password that will be used to send the email. We suggest creating a custom one [with no 2FA](https://www.tutorialspoint.com/send-mail-from-your-gmail-account-using-python).
- `exclusions.txt` (optional), a list of assignments that you want to be excluded from the possible drafts. Note that it's not commutative: `A,B` only forbids A from gifting B, so add `B,A` as well if the pair must not exchange gifts in either direction.

Finally, you can run the script with:

```sh
./secretSanta.py --exclusions exclusions.txt participants.txt
```

The `--exclusions exclusions.txt` is optional, and `--budget` sets the maximum spend in euros (default 20), which appears in the email.

To preview the pairs without sending any email, add `--dry-run` (no `secrets.json` needed):

```sh
./secretSanta.py --exclusions exclusions.txt --dry-run participants.txt
```

To force a single assignment while keeping the rest random, pass `--pin Giver,Receiver` (repeatable):

```sh
./secretSanta.py --exclusions exclusions.txt --pin "Lorenz,Chiara" participants.txt
```

Pins are validated: the script refuses a pin that is excluded, that would make someone gift themselves, or that contradicts another pin.

To fix the whole assignment instead, pass `--order` with every participant name in the order they gift: each person gives to the next one, and the last gives to the first.

```sh
./secretSanta.py --exclusions exclusions.txt --order "Seb,Cri,Margot,Lorenz,Fede,Gio,Anna,Chiara" participants.txt
```

The order is validated against the exclusions, and the script refuses to run if any pair in it is excluded.