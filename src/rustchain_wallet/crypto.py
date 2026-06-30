"""Wallet crypto — Ed25519 keypair generation for RustChain."""

from __future__ import annotations

import dataclasses
import secrets
from datetime import datetime

import nacl.bindings


@dataclasses.dataclass
class Wallet:
    """Represents a RustChain wallet with Ed25519 keypair."""
    
    address: str  # hex-encoded public key (64 chars)
    public_key_hex: str  # same as address
    secret_key_hex: str  # seed || pubkey (128 chars)
    created: datetime

    @classmethod
    def generate(cls) -> "Wallet":
        """Generate a new wallet with random Ed25519 keypair."""
        seed = secrets.token_bytes(32)
        pk, sk = nacl.bindings.crypto_sign_seed_keypair(seed)
        public_key_hex = pk.hex()
        
        return cls(
            address=public_key_hex,
            public_key_hex=public_key_hex,
            secret_key_hex=sk.hex(),
            created=datetime.now(),
        )

    @classmethod
    def from_secret_key_hex(cls, secret_key_hex: str) -> "Wallet":
        """Restore wallet from secret key."""
        sk_bytes = bytes.fromhex(secret_key_hex)
        # Public key is last 32 bytes of secret key
        pk_bytes = sk_bytes[32:]
        public_key_hex = pk_bytes.hex()
        
        return cls(
            address=public_key_hex,
            public_key_hex=public_key_hex,
            secret_key_hex=secret_key_hex,
            created=datetime.now(),
        )

    def sign(self, message: bytes) -> bytes:
        """Sign a message with the wallet's secret key."""
        sk_bytes = bytes.fromhex(self.secret_key_hex)
        signed = nacl.bindings.crypto_sign(message, sk_bytes)
        return signed


def generate_wallet() -> Wallet:
    """Convenience function to generate a new wallet."""
    return Wallet.generate()
