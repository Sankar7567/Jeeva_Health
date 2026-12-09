# JeevaCare — Security & Privacy Documentation

## Implemented Controls
1. **Password Hashing**: `scrypt` (`n=16384, r=8, p=1`) with 16-byte random salt per user.
2. **Session Tokens**: Random 256-bit tokens stored as SHA-256 hashes in `sessions` with expiration and explicit revocation on logout/password change.
3. **Patient & Family Isolation**: Every profile, document, record, reminder, and AI conversation query filters by `account_user_id` and `profile_id`.
4. **Consent-Based Clinician Access**: Clinicians only see `allowed_record_ids` on non-revoked, non-expired `consent_shares`.
5. **Audit Logging**: All auth events, profile changes, uploads, record confirmations, clinician verifications, shares, revocations, and denied access attempts are logged without storing passwords, tokens, or raw medical text.
6. **File Validation**: Magic-byte + MIME verification, 20 MB limit, UUID filenames stored outside web root.
7. **Synthetic Data Only**: All demonstration profiles and records are fictional and marked `is_demo_data = true`.

## Prototype Limitations (Honest Disclosure)
- Local LAN transport between Android and laptop uses HTTP (`network_security_config.xml`) for zero-config local Wi-Fi demos; production deployment requires TLS/HTTPS with valid certificates.
- SQLite database and local uploads are protected by OS filesystem permissions; full-disk encryption (LUKS/FileVault) is recommended on the host laptop.
- This is a local prototype, not a certified EMR or officially integrated ABDM/eSanjeevani/SANJEEVANI system.
