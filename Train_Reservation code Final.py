VALID_CATEGORIES = ["SLEEPER", "AC", "GENERAL"]
def create_passenger(name, age, category, preferred_coach=None,
                     ticket_id=None, medical_emergency=False):
    return {
        "ticket_id": ticket_id,
        "name": name,
        "age": age,
        "category": category.upper(),
        "preferred_coach": preferred_coach.upper() if preferred_coach else None,
        "medical_emergency": medical_emergency,
        "berth": None,
        "displaced": False
    }

def init_berths(capacity):
    berth_types = ["LB", "MB", "UB", "SL", "SU"]
    berths = []
    for i in range(capacity):
        berth_type = berth_types[i % len(berth_types)]
        berths.append(f"{berth_type}-{i + 1}")
    return berths

def create_coach(coach_no, category, capacity, next_coach=None):
    berths = init_berths(capacity)
    return {
        "coach_no": coach_no.upper(),
        "category": category.upper(),
        "capacity": capacity,
        "passengers": [],
        "berths": berths,
        "available_berths": set(berths),
        "next": next_coach
    }

def create_system():
    return {
        "head": None,
        "coach_map": {},
        "ticket_num": 1,
        "waiting_lists": {
            category: [] for category in VALID_CATEGORIES
        },
        "reallocation_logs": []
    }

def next_ticket_id(rms):
    ticket_id = f"TKT-{rms['ticket_num']}"
    rms["ticket_num"] += 1
    return ticket_id

def coaches_list(rms):
    nodes = []
    current = rms["head"]
    while current is not None:
        nodes.append(current)
        current = current["next"]
    return nodes

def find_coach(rms, coach_no):
    if not coach_no:
        return None
    code = coach_no.strip().upper()
    return rms["coach_map"].get(code)

def occupied_count(coach):
    return len(coach["passengers"])

def available_seats(coach):
    return len(coach["available_berths"])

def unlink_coach(rms, coach_no):
    target = coach_no.strip().upper()
    previous = None
    current = rms["head"]
    while current is not None:
        if current["coach_no"] == target:
            if previous is None:
                rms["head"] = current["next"]
            else:
                previous["next"] = current["next"]
            current["next"] = None
            rms["coach_map"].pop(target, None)
            return current
        previous = current
        current = current["next"]
    return None

def insert_node_at(rms, node, position=None):
    if rms["head"] is None:
        node["next"] = None
        rms["head"] = node
        return
    if position is None:
        current = rms["head"]
        while current["next"] is not None:
            current = current["next"]
        current["next"] = node
        node["next"] = None
        return
    if position <= 0:
        print("[ERROR] Position must be 1 or greater.")
        return
    if position == 1:
        node["next"] = rms["head"]
        rms["head"] = node
        return
    current = rms["head"]
    current_position = 1
    while current["next"] is not None and current_position < position - 1:
        current = current["next"]
        current_position += 1
    if current_position < position - 1:
        print("[NOTICE] Position exceeds train length. Coach added at the end.")
    node["next"] = current["next"]
    current["next"] = node

def priority_order(passengers):
    medical = []
    seniors = []
    normal = []
    for passenger in passengers:
        if passenger.get("medical_emergency"):
            medical.append(passenger)
        elif passenger["age"] >= 60:
            seniors.append(passenger)
        else:
            normal.append(passenger)
    return medical + seniors + normal

def waiting_priority_order(passengers):
    displaced = []
    ordinary = []
    for passenger in passengers:
        if passenger.get("displaced", False):
            displaced.append(passenger)
        else:
            ordinary.append(passenger)
    displaced = priority_order(displaced)
    ordinary = priority_order(ordinary)
    return displaced + ordinary

def release_berth(coach, berth):
    if berth is not None:
        coach["available_berths"].add(berth)

def find_free_berth(coach, passenger, berth_group):
    for berth in coach["berths"]:
        if berth not in coach["available_berths"]:
            continue
        is_lower = berth.startswith("LB-")
        if berth_group == "LOWER" and is_lower:
            return berth
        if berth_group == "NON_LOWER" and not is_lower:
            return berth
        if berth_group == "ANY":
            return berth
    return None

def assign_berth_across_coaches(coaches, passenger):
    needs_lower = (
        passenger.get("medical_emergency", False)
        or passenger["age"] >= 60
    )
    if needs_lower:
        for coach in coaches:
            berth = find_free_berth(coach, passenger, "LOWER")
            if berth is not None:
                coach["available_berths"].remove(berth)
                return coach, berth
        for coach in coaches:
            berth = find_free_berth(coach, passenger, "ANY")
            if berth is not None:
                coach["available_berths"].remove(berth)
                return coach, berth
    else:
        for coach in coaches:
            berth = find_free_berth(coach, passenger, "NON_LOWER")
            if berth is not None:
                coach["available_berths"].remove(berth)
                return coach, berth
        for coach in coaches:
            berth = find_free_berth(coach, passenger, "ANY")
            if berth is not None:
                coach["available_berths"].remove(berth)
                return coach, berth
    return None, None

def try_seat_passenger(rms, passenger, preferred_coach_no=None):
    all_coaches = coaches_list(rms)
    matching_coaches = []
    if preferred_coach_no:
        preferred = find_coach(rms, preferred_coach_no)
        if preferred is not None:
            if preferred["category"] == passenger["category"]:
                matching_coaches.append(preferred)
    for coach in all_coaches:
        if coach["category"] != passenger["category"]:
            continue
        if preferred_coach_no:
            if coach["coach_no"] == preferred_coach_no.strip().upper():
                continue
        matching_coaches.append(coach)
    available_coaches = []
    for coach in matching_coaches:
        if available_seats(coach) > 0:
            available_coaches.append(coach)
    if not available_coaches:
        return None
    coach, berth = assign_berth_across_coaches(
        available_coaches,
        passenger
    )
    if coach is None:
        return None
    passenger["berth"] = berth
    coach["passengers"].append(passenger)
    passenger["displaced"] = False
    return coach["coach_no"]

def add_coach(rms, coach_no, category, capacity, position=None):
    code = coach_no.strip().upper()
    cat = category.strip().upper()
    if not code:
        print("[ERROR] Coach number cannot be empty.")
        return False
    if cat not in VALID_CATEGORIES:
        print("[ERROR] Invalid coach category.")
        return False
    if find_coach(rms, code) is not None:
        print("[ERROR] Duplicate coach number is not allowed.")
        return False
    if capacity <= 0:
        print("[ERROR] Coach capacity must be positive.")
        return False
    if position is not None and position <= 0:
        print("[ERROR] Position must be 1 or greater.")
        return False
    new_coach = create_coach(code, cat, capacity)
    insert_node_at(rms, new_coach, position)
    rms["coach_map"][code] = new_coach
    print(f"[ADDED] Coach {code} added successfully.")
    allocate_from_waiting_list(rms, cat)
    return True

def move_coach(rms, coach_no, new_position=None):
    code = coach_no.strip().upper()
    if find_coach(rms, code) is None:
        print("[ERROR] Coach does not exist.")
        return False
    if new_position is not None and new_position <= 0:
        print("[ERROR] Position must be 1 or greater.")
        return False
    node = unlink_coach(rms, code)
    if node is None:
        return False
    total_after_removal = len(coaches_list(rms))
    if new_position is not None and new_position > total_after_removal + 1:
        print("[NOTICE] Position exceeds train length. Coach moved to the end.")
        new_position = total_after_removal + 1
    insert_node_at(rms, node, new_position)
    rms["coach_map"][code] = node
    print(f"[MOVED] Coach {code} rearranged successfully.")
    return True

def allocate_waiting_group(rms, category, passengers):
    remaining = []
    ordered_passengers = priority_order(passengers)
    for passenger in ordered_passengers:
        assigned = try_seat_passenger(
            rms,
            passenger,
            passenger["preferred_coach"]
        )
        if assigned is not None:
            print(
                f"[WL -> CONFIRMED] "
                f"{passenger['ticket_id']} "
                f"{passenger['name']} "
                f"allotted Coach {assigned}, "
                f"Berth {passenger['berth']}"
            )
        else:
            remaining.append(passenger)
    return remaining

def allocate_from_waiting_list(rms, category):
    cat = category.strip().upper()
    if cat not in VALID_CATEGORIES:
        return
    waiting = rms["waiting_lists"][cat]
    ordered = waiting_priority_order(waiting)
    remaining = []
    displaced = []
    ordinary = []
    for passenger in ordered:
        if passenger.get("displaced", False):
            displaced.append(passenger)
        else:
            ordinary.append(passenger)
    remaining.extend(
        allocate_waiting_group(rms, cat, displaced)
    )
    remaining.extend(
        allocate_waiting_group(rms, cat, ordinary)
    )
    rms["waiting_lists"][cat] = waiting_priority_order(remaining)

def reserve_ticket(rms, name, age, category,
                   preferred_coach=None, medical_emergency=False):
    clean_name = name.strip()
    cat = category.strip().upper()
    pref = None
    if preferred_coach:
        pref = preferred_coach.strip().upper()
    if not clean_name:
        print("[ERROR] Passenger name cannot be empty.")
        return
    if age < 0:
        print("[ERROR] Age cannot be negative.")
        return
    if cat not in VALID_CATEGORIES:
        print("[ERROR] Invalid passenger category.")
        return
    passenger = create_passenger(
        clean_name,
        age,
        cat,
        pref,
        next_ticket_id(rms),
        medical_emergency
    )
    assigned = try_seat_passenger(rms, passenger, pref)
    if assigned is not None:
        print(
            f"[BOOKED] {passenger['ticket_id']} "
            f"{passenger['name']} -> Coach {assigned} "
            f"Category: {cat} "
            f"Berth: {passenger['berth']}"
        )
        return
    passenger["displaced"] = False
    rms["waiting_lists"][cat].append(passenger)
    position = len(rms["waiting_lists"][cat])
    print(
        f"[WAITING] No seat available in {cat}. "
        f"{passenger['ticket_id']} {passenger['name']} "
        f"added to waiting list number {position}"
    )

def cancel_ticket(rms, ticket_id):
    target = ticket_id.strip().upper()
    if not target:
        print("[ERROR] Enter a ticket ID.")
        return False
    for coach in coaches_list(rms):
        for index, passenger in enumerate(coach["passengers"]):
            if passenger["ticket_id"].upper() == target:
                removed = coach["passengers"].pop(index)
                release_berth(coach, removed["berth"])
                print(
                    f"[CANCELLED] {removed['ticket_id']} "
                    f"{removed['name']} from Coach {coach['coach_no']}"
                )
                allocate_from_waiting_list(rms, coach["category"])
                return True
    for category in VALID_CATEGORIES:
        waiting = rms["waiting_lists"][category]
        for index, passenger in enumerate(waiting):
            if passenger["ticket_id"].upper() == target:
                removed = waiting.pop(index)
                print(
                    f"[CANCELLED WL] {removed['ticket_id']} "
                    f"{removed['name']} removed from "
                    f"{category} waiting list."
                )
                return True
    print("[NOT FOUND] Ticket ID not found.")
    return False

def remove_coach(rms, coach_no):
    code = coach_no.strip().upper()
    removed = unlink_coach(rms, code)
    if removed is None:
        print("[ERROR] Coach does not exist.")
        return False
    category = removed["category"]
    cancelled_no = removed["coach_no"]
    print(
        f"[REMOVED] Coach {cancelled_no} "
        f"({category}) removed from train."
    )
    displaced_now = []
    for passenger in removed["passengers"]:
        passenger["berth"] = None
        passenger["displaced"] = True
        displaced_now.append(passenger)
    waiting = rms["waiting_lists"][category]
    old_displaced = []
    ordinary_waiting = []
    for passenger in waiting:
        if passenger.get("displaced", False):
            old_displaced.append(passenger)
        else:
            ordinary_waiting.append(passenger)
    all_displaced = displaced_now + old_displaced
    all_displaced = priority_order(all_displaced)
    ordinary_waiting = priority_order(ordinary_waiting)
    updated_waiting = []
    newly_displaced_ids = {
        passenger["ticket_id"] for passenger in displaced_now
    }
    for passenger in all_displaced:
        was_newly_displaced = passenger["ticket_id"] in newly_displaced_ids
        assigned = try_seat_passenger(
            rms,
            passenger,
            passenger["preferred_coach"]
        )
        if assigned is not None:
            passenger["displaced"] = False
            if was_newly_displaced:
                message = (
                    f"Reallocated {passenger['ticket_id']} "
                    f"{passenger['name']} from cancelled Coach "
                    f"{cancelled_no} to Coach {assigned}, "
                    f"Berth {passenger['berth']}."
                )
            else:
                message = (
                    f"Previously displaced passenger "
                    f"{passenger['ticket_id']} {passenger['name']} "
                    f"reallocated during removal of Coach "
                    f"{cancelled_no} to Coach {assigned}, "
                    f"Berth {passenger['berth']}."
                )
            rms["reallocation_logs"].append(message)
            print("[REALLOCATED]", message)
        else:
            passenger["displaced"] = True
            updated_waiting.append(passenger)
            if was_newly_displaced:
                message = (
                    f"{passenger['ticket_id']} {passenger['name']} "
                    f"could not be reallocated after Coach "
                    f"{cancelled_no} was cancelled and remains "
                    f"in the displaced priority waiting list."
                )
            else:
                message = (
                    f"Previously displaced passenger "
                    f"{passenger['ticket_id']} {passenger['name']} "
                    f"could not be reallocated during removal of "
                    f"Coach {cancelled_no} and remains in the "
                    f"displaced priority waiting list."
                )
            rms["reallocation_logs"].append(message)
            print("[WAITING]", message)
    for passenger in ordinary_waiting:
        assigned = try_seat_passenger(
            rms,
            passenger,
            passenger["preferred_coach"]
        )
        if assigned is None:
            passenger["displaced"] = False
            updated_waiting.append(passenger)
    rms["waiting_lists"][category] = waiting_priority_order(
        updated_waiting
    )
    return True

def show_coaches(rms):
    print("\n--- COACHES IN TRAIN ---")
    nodes = coaches_list(rms)
    if not nodes:
        print("No coaches in train. HEAD -> None")
        return
    line = "HEAD"
    for index, coach in enumerate(nodes):
        line += (
            f" -> [{index + 1}] "
            f"{coach['coach_no']} "
            f"({coach['category']})"
        )
    line += " -> None"
    print(line)

def show_passengers_and_seats(rms):
    print("\n--- COACH PASSENGERS & SEATS ---")
    nodes = coaches_list(rms)
    if not nodes:
        print("No coaches available.")
        return
    total_capacity = 0
    total_occupied = 0
    for index, coach in enumerate(nodes):
        occupied = occupied_count(coach)
        available = available_seats(coach)
        percentage = (
            occupied * 100.0 / coach["capacity"]
        )
        total_capacity += coach["capacity"]
        total_occupied += occupied
        print(
            f"\n[{index + 1}] Coach {coach['coach_no']} "
            f"({coach['category']}) | "
            f"{occupied}/{coach['capacity']} "
            f"({percentage:.1f}%) | "
            f"Free: {available}"
        )
        if not coach["passengers"]:
            print("    No passengers.")
        for passenger_index, passenger in enumerate(coach["passengers"]):
            medical_tag = ""
            if passenger.get("medical_emergency"):
                medical_tag = " [MEDICAL EMERGENCY]"
            print(
                f"    {passenger_index + 1}. "
                f"{passenger['ticket_id']} "
                f"{passenger['name']} "
                f"(Age: {passenger['age']}, "
                f"Berth: {passenger['berth']})"
                f"{medical_tag}"
            )
    overall_percentage = 0.0
    if total_capacity > 0:
        overall_percentage = (
            total_occupied * 100.0 / total_capacity
        )
    print(
        f"\nTotal: {total_occupied}/{total_capacity} "
        f"({overall_percentage:.1f}%) | "
        f"Free: {total_capacity - total_occupied}"
    )

def show_waiting_and_logs(rms):
    print("\n--- WAITING LISTS ---")
    for category in VALID_CATEGORIES:
        waiting = rms["waiting_lists"][category]
        print(f"\n{category}: {len(waiting)} waiting")
        if not waiting:
            print("  None")
            continue
        ordered = waiting_priority_order(waiting)
        for index, passenger in enumerate(ordered):
            preferred = ""
            if passenger["preferred_coach"]:
                preferred = f" [Preferred: {passenger['preferred_coach']}]"
            medical_tag = ""
            if passenger.get("medical_emergency"):
                medical_tag = " [MEDICAL EMERGENCY]"
            displaced_tag = ""
            if passenger.get("displaced", False):
                displaced_tag = " [DISPLACED CONFIRMED PASSENGER]"
            print(
                f"  {index + 1}. "
                f"{passenger['ticket_id']} "
                f"{passenger['name']} "
                f"(Age: {passenger['age']})"
                f"{preferred}{medical_tag}{displaced_tag}"
            )
    print("\n--- REALLOCATION HISTORY ---")
    if not rms["reallocation_logs"]:
        print("None")
        return
    for index, message in enumerate(rms["reallocation_logs"]):
        print(f"  {index + 1}. {message}")

def show_all(rms):
    show_coaches(rms)
    show_passengers_and_seats(rms)
    show_waiting_and_logs(rms)

def parse_int(text):
    cleaned = text.strip()
    if not cleaned:
        return None
    if cleaned.startswith("-"):
        if cleaned[1:].isdigit():
            return -int(cleaned[1:])
        return None
    if cleaned.isdigit():
        return int(cleaned)
    return None

def print_menu_once():
    print("\n" + "=" * 55)
    print("DYNAMIC TRAIN COACH RESERVATION & REALLOCATION SYSTEM")
    print("=" * 55)
    print("1. Add Coach")
    print("2. Reserve Ticket")
    print("3. Cancel Ticket")
    print("4. Remove / Cancel Coach")
    print("5. Rearrange / Move Coach")
    print("6. Show All Details")
    print("0. Exit")
    print("=" * 55)

def run_cli():
    rms = create_system()
    print("\nWelcome to the Train Reservation System!")
    print_menu_once()
    while True:
        choice = input("\nEnter choice (0-6): ").strip()
        if choice == "1":
            coach_no = input(
                "Coach number (e.g., S1, A1, G1): "
            ).strip()
            category = input(
                "Category (SLEEPER / AC / GENERAL): "
            ).strip()
            capacity_text = input(
                "Coach capacity: "
            ).strip()
            position_text = input(
                "Insert position (press Enter for end): "
            ).strip()
            capacity = parse_int(capacity_text)
            if capacity is None:
                print("[ERROR] Capacity must be a whole number.")
                continue
            position = None
            if position_text != "":
                position = parse_int(position_text)
                if position is None:
                    print("[ERROR] Position must be a whole number.")
                    continue
                if position <= 0:
                    print("[ERROR] Position must be 1 or greater.")
                    continue
            add_coach(
                rms,
                coach_no,
                category,
                capacity,
                position
            )
        elif choice == "2":
            name = input("Passenger name: ").strip()
            age_text = input("Passenger age: ").strip()
            category = input(
                "Category (SLEEPER / AC / GENERAL): "
            ).strip()
            preferred_coach = input(
                "Preferred coach (optional): "
            ).strip()
            medical_input = input(
                "Medical emergency? (y/n): "
            ).strip().lower()
            age = parse_int(age_text)
            if age is None:
                print("[ERROR] Age must be a whole number.")
                continue
            medical_emergency = medical_input in ("y", "yes")
            reserve_ticket(
                rms,
                name,
                age,
                category,
                preferred_coach or None,
                medical_emergency
            )
        elif choice == "3":
            ticket_id = input(
                "Enter unique Ticket ID: "
            ).strip()
            cancel_ticket(rms, ticket_id)
        elif choice == "4":
            coach_no = input(
                "Coach number to remove/cancel: "
            ).strip()
            remove_coach(rms, coach_no)
        elif choice == "5":
            coach_no = input(
                "Coach number to move: "
            ).strip()
            position_text = input(
                "New position (press Enter for end): "
            ).strip()
            position = None
            if position_text != "":
                position = parse_int(position_text)
                if position is None:
                    print("[ERROR] Position must be a whole number.")
                    continue
                if position <= 0:
                    print("[ERROR] Position must be 1 or greater.")
                    continue
            move_coach(
                rms,
                coach_no,
                position
            )
        elif choice == "6":
            show_all(rms)
        elif choice == "0":
            print("\nExiting system. Goodbye!")
            break
        else:
            print("[ERROR] Invalid menu option. Please enter 0 to 6.")

        print("\n" + "-" * 55 + "\n")

if __name__ == "__main__":
    run_cli()