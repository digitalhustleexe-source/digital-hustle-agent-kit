"""Check per-agent and team token and USD limits from local usage records."""
import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path


def integer(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected a nonnegative integer")
    return value


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError("expected fields: " + keys)
    return obj


def name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected a nonempty name")
    return value


def limits(rule):
    fields(rule, "tokens usd")
    amount = Decimal(str(rule["usd"]))
    if not amount.is_finite() or amount < 0 or amount > 10**10 or amount.as_tuple().exponent < -8:
        raise ValueError("invalid USD limit")
    return integer(rule["tokens"]), int(amount * 100_000_000)


def check(config, events):
    fields(config, "team agents models")
    if not all(isinstance(config[k], dict) and config[k] for k in ("agents", "models")):
        raise ValueError("define agents and models")
    caps = {name(k): limits(v) for k, v in config["agents"].items()}
    prices = {}
    for model, rate in config["models"].items():
        fields(rate, "input cached output")
        prices[name(model)] = tuple(integer(rate[k]) for k in ("input", "cached", "output"))
    totals = {agent: [0, 0, 0, 0] for agent in caps}
    seen = set()
    for event in events:
        uid = name(event["id"])
        if uid in seen:
            raise ValueError("duplicate response ID")
        seen.add(uid)
        row = totals[name(event["agent"])]
        normal, cached, output = prices[name(event["model"])]
        usage = event["usage"]
        incoming = integer(usage["input_tokens"])
        hit = integer(usage.get("input_tokens_details", {}).get("cached_tokens", 0))
        outgoing = integer(usage["output_tokens"])
        if hit > incoming:
            raise ValueError("cached tokens exceed input")
        cost = (incoming - hit) * normal + hit * cached + outgoing * output
        for i, value in enumerate((incoming, hit, outgoing, cost)):
            row[i] += value

    def summary(row, cap):
        incoming, hit, outgoing, cost = row
        count = incoming + outgoing
        reasons = [key for key, n, maximum in zip(("tokens", "usd"), (count, cost), cap)
                   if n > maximum]
        return dict(input=incoming, cached=hit, output=outgoing, tokens=count,
                    usd=f"{cost // 100000000}.{cost % 100000000:08d}", exceeded=reasons)

    agents = {a: summary(v, caps[a]) for a, v in totals.items()}
    team = summary(list(map(sum, zip(*totals.values()))), limits(config["team"]))
    over = any(row["exceeded"] for row in [team, *agents.values()])
    return dict(decision="OVER" if over else "PASS", responses=len(seen), team=team, agents=agents)


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate JSON key")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("events", type=Path)
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf8"), object_pairs_hook=unique,
                            parse_float=Decimal)
        with args.events.open(encoding="utf8") as stream:
            report = check(config, (json.loads(line, object_pairs_hook=unique)
                                    for line in stream if line.strip()))
        if not report["responses"]:
            raise ValueError("empty ledger")
    except (OSError, ValueError, ArithmeticError, KeyError, AttributeError, TypeError, RecursionError):
        print("Invalid budget or usage. Check file paths, IDs, models and token counts.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(report["decision"] == "OVER")


if __name__ == "__main__":
    sys.exit(main())
