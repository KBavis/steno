"""Every night: makes the list for each sailing on the next day. Run it with the bookings file and the day."""
import json
import sys

from manifests import passenger_list
from sailing import next_day

if __name__ == "__main__":
    with open(sys.argv[1]) as file:
        sailings = json.load(file)
    for sailing in next_day(sailings, sys.argv[2]):
        print(json.dumps(passenger_list(sailing["to"], sailing["passengers"])))
