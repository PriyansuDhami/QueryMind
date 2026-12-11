"""Provision an authorized installation member when public registration is disabled."""
import argparse
import getpass
import os
from sqlalchemy import select
from .connections import provision, OPERATIONS
from .auth import hasher
from .contracts import Register
from .db import SessionLocal
from .models import User

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['create-user', 'add-connection'])
    parser.add_argument('email')
    parser.add_argument('--name')
    parser.add_argument('--read-url-env')
    parser.add_argument('--write-url-env')
    parser.add_argument('--schema', action='append', default=[])
    parser.add_argument('--table', action='append', default=[])
    parser.add_argument('--operations', nargs='+', choices=sorted(OPERATIONS), default=['SELECT'])
    args = parser.parse_args()
    if args.command == 'add-connection':
        if not args.read_url_env or not os.environ.get(args.read_url_env):
            raise SystemExit('Set the reader DSN in the environment variable named by --read-url-env.')
        with SessionLocal() as db:
            owner = db.scalar(select(User).where(User.email == args.email.strip().lower()))
            if not owner:
                raise SystemExit('Provision the user first.')
            record = provision(db, owner.id, args.name or input('Connection name: '), os.environ[args.read_url_env], os.environ.get(args.write_url_env) if args.write_url_env else None, args.table or ['*'], args.schema, args.operations)
            db.commit()
            print('Provisioned connection ' + record.id + ' for ' + owner.email + '. Credentials are encrypted and were not printed.')
        return
    name = input('Name: ')
    password = getpass.getpass('Password (12+ characters): ')
    if password != getpass.getpass('Confirm password: '):
        raise SystemExit('Passwords differ.')
    body = Register(email=args.email, name=name, password=password)
    with SessionLocal() as db:
        db.add(User(email=body.email, name=body.name, password_hash=hasher.hash(body.password)))
        db.commit()
    print('User provisioned for this installation’s shared workspace.')

if __name__ == '__main__':
    main()
