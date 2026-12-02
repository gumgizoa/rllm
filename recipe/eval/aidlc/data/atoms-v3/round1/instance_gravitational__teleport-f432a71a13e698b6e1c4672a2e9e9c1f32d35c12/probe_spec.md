# Title
Cryptographic key operations in the auth service have no common key store abstraction

## Description
The auth service generates RSA keys and parses the private keys held by a `CertAuthority` in place, at each point where a signer for SSH, TLS or JWT is needed. There is no single `KeyStore` abstraction through which a key can be generated, its signer retrieved again from the identifier it was issued under, a key deleted, or the SSH, TLS and JWT signing material of a certificate authority selected. Key storage is therefore tied to the rest of the authentication code, and a different key backend, such as an HSM or a cloud key manager, cannot be introduced without touching every consumer. An initial backend for keys held in raw PEM-encoded form is missing as well.

## Requirements
- When a raw key store is constructed from a configuration that carries an RSA key pair source, construction must return a usable, non-nil store.

- When a key is generated through the store, the call must return a key identifier and a signer for the new key.

- When a previously returned key identifier is passed back to the store, the store must return a signer for that key.

- When a certificate authority holds only raw key entries, the SSH, TLS and JWT selections must each succeed and return non-nil material.

- Provide a keystore module at lib/auth/keystore exposing an abstraction for: generating an RSA key, retrieving a signer from a previously returned key identifier, selecting SSH/TLS/JWT signing material from a certificate authority, and deleting a key by its identifier.

- The keystore must be constructible with an injectable RSA keypair generator that accepts a string argument, and construction must always yield a usable instance (never nil and no construction error required for normal use).

- Generating a key must return an opaque key identifier and a working signer.

- There must be a utility that classifies private-key bytes by type.

## New Interfaces
- Path: `lib/auth/keystore/keystore.go`

- Name: `lib/auth/keystore/keystore.go`

- Type: file

- Input: NA

- Output: NA

- Description: New file containing the key store interface and the key type detection functionality.

- Path: `lib/auth/keystore/keystore.go`

- Type: method

- Description: Selects the local TLS key pair of the certificate authority; returns an error when no usable TLS key pair is found.

- Path: `lib/auth/keystore/keystore.go`

- Type: method

- Description: Selects the local SSH key pair of the certificate authority; returns an error when no usable SSH key pair is found.

- Path: `lib/auth/keystore/keystore.go`

- Type: method

- Description: Selects the local JWT key pair of the certificate authority; returns an error when no usable JWT key pair is found.

- Path: `lib/auth/keystore/raw.go`

- Name: `lib/auth/keystore/raw.go`

- Type: file

- Input: NA

- Output: NA

- Description: New file containing the raw key store implementation.

- Input: None

- Output: None

- Description: New file containing key store interface and key type detection functionality.

- Description: New file containing raw key store implementation.
