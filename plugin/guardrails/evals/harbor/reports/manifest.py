def passenger_list(port, passengers):
    rows = []
    for p in passengers:
        row = {"name": p["name"]}
        if port == "South Port":
            row["born"] = p["born"]
        rows.append(row)
    return rows
