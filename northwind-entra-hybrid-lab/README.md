# Enterprise identity and access management lab

Microsoft Entra ID with hybrid Active Directory, aligned to SC-300.

## What this lab is

I built a full enterprise identity environment for a fictional organisation, Northwind Data Systems. It covers on-premises Active Directory, cloud identity, Zero Trust and identity governance.

This was not a guided click-through. I worked through 110 structured tasks across 12 phases, fixed real sync errors, corrected Conditional Access policies that were too strict, and broke things and then repaired them. The aim was practical depth that a certificate alone does not give.

## Lab environment

| Component | Detail |
|---|---|
| Tenant | northwinddata.onmicrosoft.com |
| On-premises domain | northwind.local (DC1 and DC2, Windows Server 2022) |
| Users | 40 to 50 hybrid and cloud-only users |
| Licence tier | Microsoft Entra ID P2 |
| Clients | Windows 10 and 11 |
| Sync tool | Azure AD Connect (Entra Connect) |

![Architecture](https://github.com/user-attachments/assets/09ef3452-09bd-45d8-bad7-3a48e75f3ab0)

## What I covered

### Phase 1: Tenant foundation
Custom domain with DNS verification, company branding, break-glass accounts and password protection policies.

![Sign-in page](https://github.com/user-attachments/assets/305f8e60-7f77-4d1b-b872-8bbb0c62054a)

### Phase 2: Administrative units and scoped delegation
Department-based administrative units with dynamic membership rules. Helpdesk Admin, User Admin and Authentication Admin roles were delegated per department, so HR admins can only manage HR users. A restricted management unit protects executive accounts, even from Global Administrators.

![Administrative unit](https://github.com/user-attachments/assets/612568f2-7c62-45f2-8987-fa756299db0f)

### Phase 3: Advanced group management
Microsoft 365 groups, dynamic security groups with complex attribute rules, group nesting using the cloud AGDLP model, group-based licensing and group writeback to on-premises Active Directory.

![Dynamic groups](https://github.com/user-attachments/assets/2ebe58b1-6841-4f0b-a7fd-e9b383eb4222)
![Dynamic rules](https://github.com/user-attachments/assets/68166a2c-ab98-474f-a5f8-42aa30331ef9)

### Phase 4: RBAC and custom roles
Audited existing role assignments, designed a least-privilege RBAC model, created a custom Entra ID role (`NWD-ServiceDesk-UserEditor`) with specific permissions granted and blocked, and configured PIM-eligible role assignments.

![Custom role](https://github.com/user-attachments/assets/8150e69c-778a-4e4c-b99d-d700c7155f38)

### Phase 5: Authentication and passwordless
Microsoft Authenticator with number matching to prevent MFA fatigue, SSPR with on-premises writeback, a Temporary Access Pass for new starters, a FIDO2 security key policy and passwordless phone sign-in.

![Password reset](https://github.com/user-attachments/assets/61b9d731-b18c-4b42-9405-91a52113fd49)

### Phase 6: Conditional Access (Zero Trust)
A full policy stack: baseline MFA for all users, a legacy authentication block, location-based policies for Finance, compliant device requirements, risk-based MFA, a block for high-risk users, Terms of Use enforcement and session controls. Each policy ran in report-only mode and was checked with the What If tool before it was enabled.

![Conditional Access policy](https://github.com/user-attachments/assets/d782ad93-4a88-4e75-ac96-7d3a3fdb5a47)
![Conditional Access policy detail](https://github.com/user-attachments/assets/66aa927b-f334-45b6-aa59-f73c65b5c373)

### Phase 7: Identity protection
Risk-based policies, investigation of risky sign-ins, remediation of a simulated credential breach, real-time SOC notifications, and detection tests using Tor Browser to trigger anonymous IP risk signals.

![Risky users](https://github.com/user-attachments/assets/3d111d6d-ff4c-48a5-ad19-a12f1ade2381)
![Risky sign-in](https://github.com/user-attachments/assets/dda8fd7c-a7f8-42a7-8749-de3719fd73fa)

### Phase 8: Hybrid identity
Azure AD Connect with password hash sync and password writeback, OU filtering to exclude servers and service account OUs, attribute filtering to keep personal data from syncing (for GDPR), and Seamless SSO checked on domain-joined workstations.

![Connect sync](https://github.com/user-attachments/assets/b2cae731-9692-48a9-9128-b7e434e8d200)
![Synced users](https://github.com/user-attachments/assets/6e7eef62-bce3-4a1a-ac27-39375830759a)

### Phase 9: Identity governance
Entitlement management catalogues and access packages with approval workflows, quarterly access reviews with auto-apply, and a lifecycle workflow that onboards new hires (Temporary Access Pass, group assignment and welcome email) when `employeeHireDate` is reached.

![Catalogue](https://github.com/user-attachments/assets/721c57da-aa9f-4580-ba88-dc849e3d45fa)
![Access package](https://github.com/user-attachments/assets/fa4e049d-3935-4e35-9c1c-1383946992a7)

### Phase 10: B2B guest access
External collaboration settings, B2B guest invitations, cross-tenant access with MFA trust for a partner organisation, an external-facing access package, and restricted guest directory enumeration.

![Cross-tenant access](https://github.com/user-attachments/assets/a37f12e1-1102-47e9-b267-b6daa3c52718)

### Phase 11: Enterprise applications and SSO
SAML 2.0 single sign-on, app access restricted to specific groups, SCIM automatic provisioning for joiners, movers and leavers, app roles (Finance.Viewer and Finance.Editor), and roles sent as claims in the SAML token.

![Enterprise application](https://github.com/user-attachments/assets/2ee49e9e-d403-4fec-a3cf-1e83e996d838)
![Enterprise application detail](https://github.com/user-attachments/assets/e4dae138-4833-44d2-bf70-95205e0b6cc6)

### Phase 12: Monitoring and troubleshooting
Logs exported to Log Analytics, and KQL queries to find sign-ins from outside the UK, MFA failures, stale accounts and break-glass use. Alert rules notify the SOC, and I built an identity security workbook.

## Troubleshooting scenarios

- **A user missing from an administrative unit** despite a matching department attribute. The cause was attribute sync delay plus smart quote corruption in the dynamic rule.
- **A dynamic group not updating** after an on-premises department change. I forced a delta sync and re-saved the rule to trigger reprocessing.
- **PIM activation failing** because no MFA method was registered. I issued a Temporary Access Pass to set up Authenticator.
- **SSPR not completing** for one user. The cause was a group membership gap, traced through the audit logs.
- **A Conditional Access policy locking out all users.** I recovered with the break-glass account and used What If to find the logic error.
- **A sync export error** caused by a duplicate proxyAddresses attribute. I fixed it with IdFix and PowerShell.

## Skills demonstrated

Microsoft Entra ID, Active Directory, hybrid identity, Azure AD Connect, Conditional Access, Zero Trust, PIM, RBAC, identity governance, SSPR, MFA, FIDO2, SAML SSO, SCIM provisioning, KQL, Log Analytics, SC-300.

## Conclusion

This lab shows hands-on enterprise identity and access management experience, aligned with SC-300 objectives. It covers designing secure identity architecture, implementing Zero Trust access controls, managing privileged access, keeping identity governance working at scale and troubleshooting complex IAM problems.
