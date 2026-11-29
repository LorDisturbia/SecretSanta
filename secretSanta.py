#!/usr/bin/python3

import json
import random
import argparse
import smtplib
import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os


class Participant(object):
    def __init__(self, name, email):
        self.name = name
        self.email = email

    def __repr__(self):
        return self.name


class Exclusion(object):
    def __init__(self, user1, user2):
        self.user1 = user1
        self.user2 = user2


class SecretSanta(object):
    def __init__(self, participants, exclusions=[], order=None, pins=[]):
        self.participants = participants
        self.exclusions = exclusions
        self.order = order
        self.pins = pins

    def cycle(self, ordered):
        assignments = {}
        for i, source in enumerate(ordered):
            target = ordered[(i+1) % len(ordered)]
            assignments[source.email] = target.email

        return assignments

    def pinnedOrder(self):
        successor = {}
        predecessor = {}
        for giver, receiver in self.pins:
            if giver.email == receiver.email:
                print(f'{giver} cannot gift themselves')
                exit(1)
            if giver.email in successor or receiver.email in predecessor:
                print(f'Conflicting pins around {giver} or {receiver}')
                exit(1)
            if self.isExcluded(giver, receiver):
                print(f'{giver} cannot gift {receiver}, the pair is excluded')
                exit(1)

            successor[giver.email] = receiver
            predecessor[receiver.email] = giver

        blocks = []
        for giver, _ in self.pins:
            if giver.email in predecessor:
                continue

            block = [giver]
            current = giver
            while current.email in successor:
                current = successor[current.email]
                block.append(current)
            blocks.append(block)

        pinned = {p.email for block in blocks for p in block}
        if set(successor) - pinned:
            print('Pins form a loop, drop one of them')
            exit(1)

        blocks += [[p] for p in self.participants if p.email not in pinned]
        random.shuffle(blocks)
        return [p for block in blocks for p in block]

    def assign(self):
        if (len(self.participants) < 2):
            print("You must have at least two participants")
            exit(1)

        if self.order:
            assignments = self.cycle(self.order)
            if not self.areAssignmentsAcceptable(assignments):
                print('The given order violates the exclusions')
                exit(1)
            return assignments

        sanityCheckCounter = 0
        while True:
            if self.pins:
                ordered = self.pinnedOrder()
            else:
                ordered = self.participants[:]
                random.shuffle(ordered)
            assignments = self.cycle(ordered)

            if(self.areAssignmentsAcceptable(assignments)):
                return assignments

            sanityCheckCounter += 1
            if sanityCheckCounter == 10_000:
                print('Impossible problem, check exclusions and pins')
                exit(1)

    def isExcluded(self, giver, receiver):
        for exclusion in self.exclusions:
            if exclusion.user1.email == giver.email and exclusion.user2.email == receiver.email:
                return True

        return False

    def areAssignmentsAcceptable(self, assignments):
        for exclusion in self.exclusions:
            if assignments[exclusion.user1.email] == exclusion.user2.email:
                return False

        return True


def sendEmail(text, html, recipient):
    emailCredentials = None
    with open("secrets.json") as fin:
        emailCredentials = json.load(fin)

    subject = f'#SecretSanta{datetime.datetime.now().year} 🎄 ({recipient.name})'

    gmail_user = emailCredentials['email']
    gmail_pwd = emailCredentials['password']

    smtpMessage = MIMEMultipart('alternative')
    smtpMessage['Subject'] = subject
    smtpMessage['From'] = f'Santa Claus <{gmail_user}>'
    smtpMessage['To'] = f'{recipient.name} <{recipient.email}>'

    part1 = MIMEText(text.encode('utf-8'), 'plain', 'utf-8')
    part2 = MIMEText(html.encode('utf-8'), 'html', 'utf-8')

    smtpMessage.attach(part1)
    smtpMessage.attach(part2)

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.ehlo()
        server.starttls()
        server.login(gmail_user, gmail_pwd)
        server.sendmail(gmail_user, [recipient.email], smtpMessage.as_string())
        server.close()
        print(f'Email sent')
    except:
        print(f'Failed to send mail to: {recipient}')
        raise


def notify(source, target, budget):
    text = f'''Ciao {source.name},

Ho bisogno di te!

Di solito i regali li porto io. Però l'età avanza, le prostate si infiammano e il colesterolo sale, così il medico mi ha sconsigliato i camini.

Quest'anno il portatore sano di regali sei tu. Il primo compito è portarne uno a {target.name} ({target.email}), con un budget massimo di {budget}€.

C'è solo una regola: puoi confidarti con un'unica persona.

In bocca al lupo, e che lo spirito dei maglioni brutti sia con te.

Babbo Natale 🎅'''

    html = f'''<html><head></head><body>
<p>Ciao {source.name},</p>
<p>Ho bisogno di te!</p>
<p>Di solito i regali li porto io. Però l'età avanza, le prostate si infiammano e il colesterolo sale, così il medico mi ha sconsigliato i camini.</p>
<p>Quest'anno il portatore sano di regali sei tu. Il primo compito è portarne uno a <strong>{target.name}</strong> ({target.email}), con un budget massimo di {budget}€.</p>
<p>C'è solo una regola: puoi confidarti con un'unica persona.</p>
<p>In bocca al lupo, e che lo spirito dei maglioni brutti sia con te.</p>
<p>Babbo Natale 🎅</p>
<img src="https://media2.giphy.com/media/v1.Y2lkPTc5MGI3NjExczd3bzdpZ2F0cW5uNTNwZnV4cjdiNWcybmlrbG54bnh3bHQybWQ1ZSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/S6O2GuDzHJCoVD7NFm/giphy.gif" />
</body></html>'''

    sendEmail(text, html, source)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Secret Santa Fun!")
    parser.add_argument(
        'participants', help='File containing csv for participants')
    parser.add_argument("-n", "--exclusions",
                        help="File containing csv for exclusions")
    parser.add_argument("-b", "--budget", type=int, default=20,
                        help="Maximum budget in euros, shown in the email (default 20)")
    parser.add_argument("-o", "--order",
                        help="Comma-separated participant names in gift-giving order, for a fixed assignment instead of a random one")
    parser.add_argument("-p", "--pin", action="append",
                        help="Fixed assignment as 'Giver,Receiver', repeatable; the rest stays random")
    parser.add_argument("-d", "--dry-run", action="store_true",
                        help="Print the pairs without sending any email")
    args = parser.parse_args()

    # Check secrets file
    if not args.dry_run and not os.path.exists("secrets.json"):
        print("You must have a secrets.json file with email credentials!")

    participants = []
    with open(args.participants) as fin:
        for line in fin:
            if not line.strip():
                continue

            nameAndEmail = line.rstrip().split(',')
            if len(nameAndEmail) != 2:
                print(f'Malformed participant line: {line.rstrip()}')
                exit(1)

            participants.append(Participant(nameAndEmail[0], nameAndEmail[1]))

    for field in ['name', 'email']:
        values = [getattr(p, field) for p in participants]
        duplicates = sorted({v for v in values if values.count(v) > 1})
        if duplicates:
            print(f'Duplicate {field}s in participants: {", ".join(duplicates)}')
            exit(1)

    byName = {p.name: p for p in participants}

    exclusions = []
    if args.exclusions:
        with open(args.exclusions) as fin:
            for line in fin:
                if not line.strip():
                    continue

                namesPair = [name.strip() for name in line.rstrip().split(',')]
                if len(namesPair) != 2 or any(name not in byName for name in namesPair):
                    print(f'Malformed exclusion line: {line.rstrip()}')
                    exit(1)

                exclusions.append(
                    Exclusion(byName[namesPair[0]], byName[namesPair[1]]))

    order = None
    if args.order:
        names = [name.strip() for name in args.order.split(',') if name.strip()]
        unknown = [name for name in names if name not in byName]
        if unknown:
            print(f'Unknown participants in --order: {", ".join(unknown)}')
            exit(1)
        if len(names) != len(participants) or len(set(names)) != len(names):
            print('--order must list every participant exactly once')
            exit(1)

        order = [byName[name] for name in names]

    pins = []
    if args.pin:
        if order:
            print('--order and --pin cannot be used together')
            exit(1)

        for pin in args.pin:
            names = [name.strip() for name in pin.split(',')]
            unknown = [name for name in names if name not in byName]
            if len(names) != 2 or unknown:
                print(f'--pin needs two known participants, got: {pin}')
                exit(1)

            pins.append((byName[names[0]], byName[names[1]]))

    ss = SecretSanta(participants, exclusions, order, pins)
    assignments = ss.assign()

    for participant in participants:
        target = [p for p in participants if p.email ==
                  assignments[participant.email]][0]

        if args.dry_run:
            print(f'{participant.name} -> {target.name}')
        else:
            notify(participant, target, args.budget)
