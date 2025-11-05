from collections import UserDict
from datetime import datetime, timedelta

class Field:
    def __init__(self, value):
        self.value = value
        self._validate()

    def _validate(self):
        if not self.value or not str(self.value).strip():
            raise ValueError("Field cannot be empty")

    def __str__(self):
        return str(self.value)


class Name(Field):
    def _validate(self):
        super()._validate()
        import re
        # Allow letters, spaces, hyphens, and apostrophes
        if not re.fullmatch(r"[A-Za-z\s\-']+", self.value):
            raise ValueError("Name must contain only letters, spaces, hyphens, or apostrophes")
        
class Phone(Field):
    def _validate(self):
        super()._validate()
        s = str(self.value)
        # NOTE: Only supports 10-digit phone numbers. International formats are not supported.
        if len(s) != 10 or not s.isdigit():
            raise ValueError("Phone must be exactly 10 digits")
     

class Birthday(Field):
    def __init__(self, value):
        try:
            # Validate the correctness of the data and convert the string to a datetime object
            datetime.strptime(value, "%d.%m.%Y")
            super().__init__(value)
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")


class Record:
    def __init__(self, name, phones=None):
        self.name = Name(name)
        self.phones = []
        self.birthday = None
        if phones:
            for p in phones:
                self.add_phone(p)
        self._validate()

    def _validate(self):
        if not self.name.value:
            raise ValueError("Name is required")
        for p in self.phones:
            p._validate()

    def add_phone(self, phone):
        if isinstance(phone, Phone):
            p = phone
        else:
            p = Phone(str(phone))
        self.phones.append(p)
        return p

    def remove_phone(self, phone):
        val = phone.value if isinstance(phone, Phone) else str(phone)
        for i, p in enumerate(self.phones):
            if p.value == val:
                return self.phones.pop(i)
        raise ValueError("Phone not found")

    def edit_phone(self, old_phone, new_phone):
        old_val = old_phone.value if isinstance(old_phone, Phone) else str(old_phone)
        new_val = new_phone.value if isinstance(new_phone, Phone) else str(new_phone)
        for i, p in enumerate(self.phones):
            if p.value == old_val:
                self.phones[i] = Phone(new_val)
                return self.phones[i]
        raise ValueError("Old phone not found")

    def find_phone(self, phone):
        val = phone.value if isinstance(phone, Phone) else str(phone)
        for p in self.phones:
            if p.value == val:
                return p
        return None

    def __str__(self):
        phones = "; ".join(p.value for p in self.phones) or "no phones"
        return f"Contact name: {self.name.value}, phones: {phones}"


class AddressBook(UserDict):
    def add_birthday(self, name, birthday): 
        record = self.find_record(name)
        if not record:
            return "Contact not found."
        try:
            record.birthday = Birthday(birthday)
        except ValueError as e:
            return str(e)
        return f"Birthday added for {name}."

    def show_birthday(self, name):
        record = self.find_record(name)
        if not record:
            return "Contact not found."
        if not record.birthday:
            return "Birthday not set."
        return f"{name}'s birthday is on {record.birthday.value}."

    def get_upcoming_birthdays(self):
        today = datetime.now()
        next_week = today + timedelta(days=7)
        upcoming = []
        for record in self.data.values():
            if record.birthday:
                try:
                    bday_date = datetime.strptime(record.birthday.value, "%d.%m.%Y")
                    # Compare only month and day, adjust year to this year
                    try:
                        bday_this_year = bday_date.replace(year=today.year)
                    except ValueError:
                        # Handle Feb 29 on non-leap years by using Feb 28
                        if bday_date.month == 2 and bday_date.day == 29:
                            bday_this_year = datetime(today.year, 2, 28)
                        else:
                            continue
                    if today <= bday_this_year <= next_week:
                        upcoming.append(record.name.value)
                except Exception:
                    continue
        return upcoming
    def add_record(self, record):
        if not isinstance(record, Record):
            raise TypeError("Expected Record instance")
        record._validate()
        self.data[record.name.value] = record

    def find_record(self, name):
        # exact match first
        if name in self.data:
            return self.data[name]
        # case-insensitive
        key = next((k for k in self.data if k.lower() == name.lower()), None)
        return self.data.get(key) if key else None

    def delete_record(self, name):
        # delete by exact or case-insensitive match
        if name in self.data:
            del self.data[name]
            return True
        key = next((k for k in self.data if k.lower() == name.lower()), None)
        if key:
            del self.data[key]
            return True
        return False

    def search(self, query):
        """Return list of records where name or phone contains query (case-insensitive)."""
        q = str(query).lower()
        result = []
        for record in self.data.values():
            if q in record.name.value.lower():
                result.append(record)
                continue
            for p in record.phones:
                if q in p.value:
                    result.append(record)
                    break
        return result

    def add_validation(self):
        for record in list(self.data.values()):
            record._validate()
            self.data[record.name.value] = record
    def __str__(self):
        """
        Return a string listing all contacts and their details, each on a new line.
        """
        return "\n".join(str(r) for r in self.data.values())

# CLI helpers and command implementations

def parse_input(user_input):
    parts = user_input.split()
    if not parts:
        return '', []
    cmd, *args = parts
    cmd = cmd.strip().lower()
    return cmd, args

def input_error(func):
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except KeyError:
            return "Contact not found."
        except ValueError:
            return "Give me name and phone please."
        except IndexError:
            return "Enter user name"
    return inner

@input_error
def add_contact(args, book: AddressBook):
    if len(args) < 2:
        raise ValueError
    name, phone = args[0], args[1]
    existing = book.find_record(name)
    if existing:
        existing.add_phone(phone)
        return f"Phone added to '{name}'."
    rec = Record(name, [phone])
    book.add_record(rec)
    return f"Contact '{name}' added."

@input_error
def change_contact(args, book: AddressBook):
    if len(args) < 2:
        raise ValueError
    name = args[0]
    rec = book.find_record(name)
    if not rec:
        raise KeyError
    # If two args: replace first phone (or add if none). If three args: edit specific old->new.
    if len(args) == 2:
        new_phone = args[1]
        if not rec.phones:
            rec.add_phone(new_phone)
            return f"Added phone to '{name}'."
        rec.phones[0] = Phone(new_phone)
        return f"Contact '{name}' updated."
    else:
        old_phone, new_phone = args[1], args[2]
        rec.edit_phone(old_phone, new_phone)
        return f"Contact '{name}' updated."

@input_error
def show_phone(args, book: AddressBook):
    if len(args) < 1:
        raise IndexError
    name = args[0]
    record = book.find_record(name)
    if not record:
        raise KeyError
    phones = ", ".join(p.value for p in record.phones) or "no phones"
    return f"{name}: {phones}"

def show_all(book: AddressBook):
    def format_phones(record):
        return ", ".join(p.value for p in record.phones) if record.phones else "no phones"
    if not book.data:
        return "No contacts yet."
    lines = [f"{r.name.value}: {format_phones(r)}" for r in book.data.values()]
    return "\n".join(lines)
    

def main():
    book = AddressBook()
    print("Welcome to the assistant bot!")
    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)

        if command in ["close", "exit", "goodbye", "bye"]:
            print("Good bye!")
            break
        elif command == "hello":
            print("How can I help you?")
        elif command == "add":
            print(add_contact(args, book))
        elif command == "change":
            print(change_contact(args, book))
        elif command == "show":
            if args and args[0].lower() == "all":
                print(show_all(book))
            else:
                print("Unknown show command. Use 'show all'.")
        elif command == "all":
            print(show_all(book))
        elif command == "add birthday":
            if len(args) < 2:
                print("Usage: add-birthday <name> <DD.MM.YYYY>")
                continue
            name, birthday = args[0], args[1]
            print(book.add_birthday(name, birthday))
        elif command == "show birthday":
            if len(args) < 1:
                print("Usage: show birthday <name>")
                continue
            name = args[0]
            print(book.show_birthday(name))
        elif command == "birthdays":
            print("Upcoming birthdays in the next 7 days:")
            upcoming = book.get_upcoming_birthdays()
            if upcoming:
                print(", ".join(upcoming))
        else:
            print("Invalid command.")
                



if __name__ == "__main__":
            main()
