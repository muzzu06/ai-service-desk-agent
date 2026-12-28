# Password Reset and Account Lockout

Use this article when a user forgot their password, is locked out, or keeps getting locked out after a reset. Identity verification comes before any reset.

## Symptoms

- Forgot password or password expired
- Account locked after too many failed sign-in attempts
- Sign-in works on the laptop but fails on phone email, or the reverse

## Diagnostic checklist

- Verify the requester's identity using the approved process before any reset
- Check account status in Active Directory / Entra ID: locked, disabled, or password expired
- Ask which devices and apps still hold the old password (phone mail, saved Wi-Fi, mapped drives)
- Confirm the user is signing in with the correct username format

## Resolution steps

1. Unlock the account and reset the password if policy allows; force change at next sign-in where required.
2. Have the user sign in on the main device first and confirm it works.
3. Update the saved password on phone email, VPN, and Wi-Fi to stop repeat lockouts.
4. Remind the user never to share the password, including with IT.

## Escalate when

- Lockouts repeat with no stale device found (possible attack — involve Security).
- The account is privileged or the identity cannot be verified.
