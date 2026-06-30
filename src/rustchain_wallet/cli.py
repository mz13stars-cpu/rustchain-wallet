"""RustChain Wallet CLI — Command-line RTC management tool."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

import httpx

from .client import RustChainClient, RustChainError
from .crypto import Wallet, generate_wallet

DEFAULT_BASE_URL = "https://rustchain.org"
WALLET_DIR = Path.home() / ".rustchain" / "wallets"


def cmd_generate(args: argparse.Namespace) -> None:
    """Generate a new wallet and save to disk."""
    wallet = generate_wallet()
    WALLET_DIR.mkdir(parents=True, exist_ok=True)
    
    filename = args.name or wallet.address[:16]
    path = WALLET_DIR / f"{filename}.json"
    
    data = {
        "address": wallet.address,
        "public_key_hex": wallet.public_key_hex,
        "secret_key_hex": wallet.secret_key_hex,
        "created": str(wallet.created),
    }
    path.write_text(json.dumps(data, indent=2))
    
    print(f"✅ Wallet generated: {wallet.address}")
    print(f"   Saved to: {path}")
    print(f"   ⚠️  BACK UP YOUR SECRET KEY — it cannot be recovered!")


def cmd_balance(args: argparse.Namespace) -> None:
    """Check balance for an address."""
    client = RustChainClient(base_url=args.node)
    balance = client.wallet_balance(args.address)
    
    print(f"Address: {args.address}")
    print(f"Balance: {balance.get('amount_rtc', 0)} RTC")


def cmd_send(args: argparse.Namespace) -> None:
    """Send RTC to another address."""
    client = RustChainClient(base_url=args.node)
    
    # Load wallet for signing
    wallet_path = WALLET_DIR / f"{args.from_wallet}.json"
    if not wallet_path.exists():
        # Try as address
        print(f"❌ Wallet not found: {args.from_wallet}")
        print(f"   Looked in: {WALLET_DIR}")
        sys.exit(1)
    
    wallet_data = json.loads(wallet_path.read_text())
    wallet = Wallet.from_secret_key_hex(wallet_data["secret_key_hex"])
    
    # Send
    result = client.transfer(to=args.to, amount=args.amount)
    print(f"✅ Transaction sent!")
    print(f"   TX: {result.get('tx_hash', 'pending')}")
    print(f"   Amount: {args.amount} RTC → {args.to}")


def cmd_history(args: argparse.Namespace) -> None:
    """Get transaction history for an address."""
    client = RustChainClient(base_url=args.node)
    history = client.wallet_history(args.address, limit=args.limit)
    
    txs = history.get('transactions', history.get('txs', []))
    if isinstance(txs, list):
        print(f"Transactions for {args.address}:")
        for tx in txs[:args.limit]:
            direction = "IN" if tx.get('to') == args.address else "OUT"
            amount = tx.get('amount', 0)
            print(f"  [{direction}] {amount} RTC — {tx.get('hash', '?')[:20]}...")
    else:
        print(json.dumps(history, indent=2))


def cmd_status(args: argparse.Namespace) -> None:
    """Get network status."""
    client = RustChainClient(base_url=args.node)
    
    health = client.health()
    epoch = client.epoch()
    miners = client.miners()
    
    print(f"🟢 Network: Online")
    print(f"   Version: {health.get('version')}")
    print(f"   Uptime: {health.get('uptime_s', 0) // 3600}h {(health.get('uptime_s', 0) % 3600) // 60}m")
    print(f"   Epoch: {epoch.get('epoch')} / Slot {epoch.get('slot')}")
    print(f"   Active Miners: {len(miners)}")
    print(f"   Total Supply: {epoch.get('total_supply_rtc', 0):,} RTC")
    print(f"   Epoch Pot: {epoch.get('epoch_pot')} RTC")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="rustchain-wallet",
        description="RustChain Wallet CLI — Manage RTC tokens from the terminal",
    )
    parser.add_argument("--node", default=DEFAULT_BASE_URL, help="RustChain node URL")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # generate
    gen_parser = subparsers.add_parser("generate", help="Generate a new wallet")
    gen_parser.add_argument("--name", help="Wallet filename (default: first 16 chars of address)")
    
    # balance
    bal_parser = subparsers.add_parser("balance", help="Check balance")
    bal_parser.add_argument("address", help="Wallet address to check")
    
    # send
    send_parser = subparsers.add_parser("send", help="Send RTC")
    send_parser.add_argument("--from", dest="from_wallet", required=True, help="Sender wallet name")
    send_parser.add_argument("--to", required=True, help="Recipient address")
    send_parser.add_argument("--amount", type=float, required=True, help="Amount of RTC to send")
    
    # history
    hist_parser = subparsers.add_parser("history", help="Transaction history")
    hist_parser.add_argument("address", help="Wallet address")
    hist_parser.add_argument("--limit", type=int, default=20, help="Max transactions to show")
    
    # status
    subparsers.add_parser("status", help="Network status")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    commands = {
        "generate": cmd_generate,
        "balance": cmd_balance,
        "send": cmd_send,
        "history": cmd_history,
        "status": cmd_status,
    }
    
    try:
        commands[args.command](args)
    except RustChainError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(0)


if __name__ == "__main__":
    main()
