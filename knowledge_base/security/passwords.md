# Password hashing and storage

Source-ID: security-passwords
Source-URL: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
Reviewed: 2026-12-09

## Password hashing {#hashing}

Store passwords with a purpose-built slow password hashing algorithm such as Argon2id, not reversible encryption or a fast general-purpose digest. Prefer maintained libraries with appropriate salt and work-factor handling.

## Work factors and migration {#parameters}

Balance password hashing resource costs against the threat model and the available server capacity. Plan upgrades to hashing parameters and avoid plaintext password storage or logging.

## Password verification tests {#tests}

Test registration and login with correct and incorrect passwords, and verify persisted password representations do not expose plaintext. Do not copy real credentials into fixtures.
