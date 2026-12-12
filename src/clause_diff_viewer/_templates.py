"""Clause templates for the synthetic agreements (all vendors and text are fictional)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Mutation:
    """A textual edit applied to a rendered clause; ``kind`` is the finding it should trigger."""

    find: str
    repl: str
    kind: str = ""


@dataclass(frozen=True)
class Slot:
    key: str
    text: str
    mutations: tuple[Mutation, ...] = ()


def S(key: str, text: str, *mutations: Mutation) -> Slot:
    return Slot(key, text, tuple(mutations))


M = Mutation

SECTIONS: list[tuple[str, list[Slot]]] = [
    (
        "Definitions",
        [
            S(
                "def_personal",
                '"Personal Data" means any information relating to an identified or identifiable natural person that {V} processes on behalf of the Customer in connection with the Services.',
            ),
            S(
                "def_roles",
                '"Controller", "Processor" and "Data Subject" have the meanings given in the Data Protection Laws, and the Customer is the Controller of the Personal Data while {V} acts as its Processor.',
            ),
            S(
                "def_services",
                '"Services" means the hosted analytics platform, support and related professional services described in the Order Form that {V} supplies to the Customer under the Agreement.',
            ),
            S(
                "def_laws",
                '"Data Protection Laws" means all laws and regulations applicable to the processing of Personal Data under the Agreement, including Regulation (EU) 2016/679 and its national implementations.',
            ),
            S(
                "def_incident",
                '"Security Incident" means a breach of security leading to the accidental or unlawful destruction, loss, alteration, unauthorised disclosure of, or access to, Personal Data transmitted, stored or otherwise processed by {V}.',
            ),
            S(
                "def_subprocessor",
                '"Sub-processor" means any third party engaged by {V} that processes Personal Data, excluding {V} employees and individual contractors who work under its direct supervision.',
            ),
            S(
                "def_order",
                '"Order Form" means the document signed by both parties that lists the Services, the subscription term, the fees and any additional terms agreed for the Customer\'s account.',
            ),
            S(
                "def_affiliate",
                '"Affiliate" means any entity that directly or indirectly controls, is controlled by, or is under common control with a party, where control means ownership of more than half of the voting rights.',
            ),
        ],
    ),
    (
        "Scope and Roles",
        [
            S(
                "scope_apply",
                "This Addendum applies to all Personal Data that {V} processes while providing the Services, and it prevails over any conflicting data protection term in the Agreement or the Order Form.",
            ),
            S(
                "scope_roles",
                "The Customer determines the purposes and means of processing. {V} will process Personal Data only as a Processor and will not decide for itself why or how the data is used.",
            ),
            S(
                "scope_details",
                "Annex 1 sets out the subject matter, duration, nature and purpose of the processing, the types of Personal Data and the categories of Data Subjects, and the parties will update it by written agreement.",
            ),
            S(
                "scope_customer",
                "The Customer is responsible for the accuracy and lawfulness of the Personal Data it submits and for providing every notice and obtaining every consent that the Data Protection Laws require.",
            ),
            S(
                "scope_affiliates",
                "Customer Affiliates may rely on this Addendum where they are authorised users of the Services, and the Customer will exercise their rights on their behalf through a single point of contact.",
            ),
            S(
                "scope_precedence",
                "If the Standard Contractual Clauses apply to a transfer, they prevail over this Addendum to the extent of any conflict. Otherwise the terms of this Addendum take priority over the commercial terms.",
            ),
            S(
                "scope_survival",
                "This Addendum remains in force for as long as {V} holds Personal Data on behalf of the Customer, even after the Agreement has expired or been terminated for any reason.",
            ),
            S(
                "scope_changes",
                "Either party may propose changes to this Addendum where required by a change in Data Protection Laws, and the parties will negotiate those changes in good faith and without unreasonable delay.",
            ),
        ],
    ),
    (
        "Processing Instructions",
        [
            S(
                "instr_documented",
                "{V} will process Personal Data only on the documented instructions of the Customer, including the instructions contained in the Agreement and those given through the administrative console of the Services.",
            ),
            S(
                "instr_unlawful",
                "{V} will promptly inform the Customer if, in its opinion, an instruction infringes the Data Protection Laws. {V} may suspend the affected processing until the Customer confirms or amends the instruction.",
            ),
            S(
                "no_sell",
                "{V} will not sell, rent or otherwise disclose Personal Data to any third party for that party's own commercial purposes, and will not combine it with data collected from other sources.",
                M(
                    "will not sell, rent or otherwise disclose",
                    "will sell, rent or otherwise disclose",
                    "negation_removed",
                ),
            ),
            S(
                "instr_purpose",
                "Personal Data may be used by {V} solely to deliver, secure and support the Services, and never to build advertising profiles, train unrelated products or benchmark competitors.",
            ),
            S(
                "instr_logs",
                "{V} keeps service logs that record administrative actions and processing events, and it protects those logs against tampering so that they remain reliable evidence for investigations.",
            ),
            S(
                "instr_legal",
                "Where the Data Protection Laws require {V} to process Personal Data beyond the Customer's instructions, {V} will tell the Customer about that legal requirement before processing, unless the law forbids it.",
            ),
            S(
                "instr_pseudo",
                "{V} will apply pseudonymisation to analytics workloads whenever the Customer's configuration allows, so that product usage statistics cannot be traced back to a named individual.",
            ),
            S(
                "instr_models",
                "Personal Data is excluded from any machine learning model that {V} trains for the benefit of other customers, and the Customer's content is used only to produce the Customer's own results.",
            ),
        ],
    ),
    (
        "Confidentiality and Personnel",
        [
            S(
                "conf_duty",
                "{V} will ensure that every person authorised to process Personal Data is bound by a written duty of confidentiality that continues after the end of their engagement.",
            ),
            S(
                "conf_access",
                "Access to Personal Data is limited to personnel who need it to perform the Services, and {V} reviews those access rights each quarter to remove accounts that are no longer required.",
            ),
            S(
                "conf_training",
                "All personnel complete data protection and security awareness training when they join and again every year, and {V} keeps attendance records that it can show to the Customer on request.",
                M("and again every year", "and again every second year"),
            ),
            S(
                "conf_screening",
                "Where local law permits, {V} carries out background screening of employees with administrative access to production systems before they start work.",
            ),
            S(
                "conf_remote",
                "Staff working remotely must use managed devices with full-disk encryption and automatic screen locking, and {V} may disable any device that falls short of these requirements.",
            ),
            S(
                "conf_discipline",
                "A breach of these confidentiality rules by a member of personnel leads to disciplinary action, and {V} will cooperate with the Customer in any resulting investigation.",
            ),
            S(
                "conf_government",
                "{V} will not disclose Personal Data to any government body unless the law compels it to do so. {V} will pass such a request to the Customer, where lawful, before it complies.",
            ),
        ],
    ),
    (
        "Security Measures",
        [
            S(
                "sec_overview",
                "{V} maintains technical and organisational measures appropriate to the risk, and the measures in force on the effective date are described in Annex 2 to this Addendum.",
            ),
            S(
                "sec_encrypt",
                "Personal Data is encrypted in transit using TLS 1.2 or later and at rest using AES-256, with keys managed in a hardware-backed service that separates key custody from data access.",
            ),
            S(
                "sec_network",
                "{V} segments its production network, filters inbound traffic through managed firewalls and reviews firewall rules every six months to remove entries that no longer serve a purpose.",
            ),
            S(
                "sec_vuln",
                "Vulnerability scans run weekly against internet-facing systems, and {V} remediates critical findings promptly and in line with a documented risk-based patching schedule.",
                M(
                    "remediates critical findings promptly",
                    "remediates critical findings as resources allow",
                ),
            ),
            S(
                "sec_pentest",
                "An independent firm performs a penetration test of the Services once a year, and {V} will share a summary of the results and its remediation plan with the Customer on request.",
                M("once a year", "every second year"),
            ),
            S(
                "sec_backup",
                "{V} takes encrypted backups of production databases every day, stores them in a separate facility and tests restoration at least twice a year to confirm that recovery works.",
            ),
            S(
                "sec_authn",
                "Administrative access requires multi-factor authentication, unique credentials and just-in-time privilege elevation, and shared accounts are prohibited on every production system.",
            ),
            S(
                "sec_change",
                "Changes to production systems follow a documented change management procedure with peer review and rollback plans, and emergency changes are reviewed after the event.",
            ),
            S(
                "sec_physical",
                "Data centres used for the Services hold current SOC 2 or ISO 27001 certification and enforce badge access, camera surveillance and visitor escorts at every entrance.",
            ),
        ],
    ),
    (
        "Sub-processors",
        [
            S(
                "sub_auth",
                "The Customer gives {V} general authorisation to engage Sub-processors, and the current list is published on the {V} trust page together with each Sub-processor's purpose and location.",
            ),
            S(
                "sub_notice",
                "{V} will give the Customer {sub_days} days' prior written notice before it adds or replaces a Sub-processor, so that the Customer has time to evaluate the change.",
                M("{sub_days} days' prior", "{sub_low} days' prior", "notice_shortened"),
            ),
            S(
                "sub_objection",
                "If the Customer objects to a new Sub-processor on reasonable data protection grounds, the parties will discuss the objection, and {V} will propose an alternative or let the Customer end the affected Services.",
            ),
            S(
                "sub_flowdown",
                "{V} imposes on each Sub-processor data protection obligations no less protective than those in this Addendum, and it stays fully liable for the acts and omissions of its Sub-processors.",
            ),
            S(
                "sub_due",
                "Before appointing a Sub-processor, {V} conducts a security and privacy review covering its certifications, incident history and contractual commitments, and it repeats that review every year.",
                M("repeats that review every year", "repeats that review every second year"),
            ),
            S(
                "sub_contract",
                "Copies of the data protection terms agreed with each Sub-processor are available to the Customer on request, and {V} may redact commercial terms that are unrelated to data protection.",
            ),
            S(
                "sub_emergency",
                "In an emergency replacement where a Sub-processor suddenly fails, {V} may substitute another provider at once and will notify the Customer as soon as reasonably practicable afterwards.",
            ),
        ],
    ),
    (
        "International Transfers",
        [
            S(
                "xfer_regions",
                "{V} will store and process Personal Data only within {regions}, unless the Customer agrees in writing to another location. Support personnel outside those regions have no standing access.",
                M("within {regions}", "within {regions} and in Singapore", "region_added"),
            ),
            S(
                "xfer_scc",
                "Where Personal Data is transferred to a country without an adequacy decision, the parties will rely on the Standard Contractual Clauses, which are incorporated into this Addendum by reference.",
            ),
            S(
                "xfer_tia",
                "{V} has assessed the laws of each destination country and will update that transfer impact assessment when circumstances change, sharing the outcome with the Customer on request.",
            ),
            S(
                "xfer_supplementary",
                "Supplementary measures for transfers include strong encryption with keys held in the origin region, access logging and a policy of challenging every disproportionate disclosure request.",
            ),
            S(
                "xfer_remote",
                "Remote access to Personal Data from a third country counts as a transfer, and {V} will use that access only for support cases that the Customer opens or approves.",
            ),
            S(
                "xfer_invalid",
                "If a transfer mechanism is invalidated by a court or regulator, {V} will work with the Customer to adopt a valid alternative and may suspend the affected transfer until that happens.",
            ),
            S(
                "xfer_group",
                "Intra-group transfers between {V} entities are covered by a binding intra-group agreement that applies the same protections to the Customer's data wherever it is handled.",
            ),
        ],
    ),
    (
        "Data Subject Requests and Assistance",
        [
            S(
                "dsr_notify",
                "{V} shall notify the Customer of any request received directly from a Data Subject within {dsr_days} business days and shall not respond to it unless the Customer has authorised that response.",
                M(
                    "shall notify the Customer of any request",
                    "may notify the Customer of any request",
                    "obligation_weakened",
                ),
            ),
            S(
                "dsr_tools",
                "{V} provides self-service tools in the Services that let the Customer search for, export, correct and delete an individual's records without contacting support.",
            ),
            S(
                "dsr_assist",
                "Taking account of the nature of the processing, {V} will assist the Customer with appropriate measures to respond to Data Subject requests, charging only where requests are manifestly excessive.",
                M(
                    "charging only where requests are manifestly excessive",
                    "charging a reasonable fee for each request",
                ),
            ),
            S(
                "dsr_dpia",
                "On request, {V} will provide information the Customer reasonably needs to carry out a data protection impact assessment and to consult a supervisory authority about a planned processing activity.",
            ),
            S(
                "dsr_authority",
                "If a supervisory authority contacts {V} about the Customer's Personal Data, {V} will refer it to the Customer promptly and will not answer on the Customer's behalf without permission.",
            ),
            S(
                "dsr_records",
                "{V} keeps a record of the processing activities it performs for the Customer, and it makes that record available to a supervisory authority if the authority asks for it.",
            ),
            S(
                "dsr_dpo",
                "{V} has appointed a data protection officer, whose contact details are on its trust page, and will tell the Customer within a reasonable period if that contact changes.",
            ),
            S(
                "dsr_cost",
                "Each party bears its own costs of complying with Data Subject requests, except where this Addendum or the Agreement expressly states that one party will reimburse the other.",
            ),
        ],
    ),
    (
        "Security Incidents",
        [
            S(
                "inc_notify",
                "{V} will notify the Customer of a Security Incident without undue delay and in any event within 30 days of becoming aware of it, using the security contact named in the Order Form.",
                M("within 30 days", "within 10 days", "notice_shortened"),
            ),
            S(
                "inc_content",
                "The notification will describe the nature of the incident, the categories and approximate number of records concerned, likely consequences and the measures taken or proposed to contain it.",
            ),
            S(
                "inc_cooperate",
                "{V} will cooperate with the Customer's investigation, preserve relevant evidence and provide reasonable assistance in meeting the Customer's own legal duties to notify regulators and individuals.",
            ),
            S(
                "inc_remediate",
                "Following an incident, {V} will take reasonable steps to contain the cause and prevent recurrence, and will provide a written root cause analysis once the investigation is complete.",
            ),
            S(
                "inc_comms",
                "Neither party will issue a public statement that names the other in connection with a Security Incident without prior review, except where the law requires an immediate announcement.",
            ),
            S(
                "inc_drill",
                "{V} runs an incident response exercise every year that simulates a compromise of customer data, and it updates its response playbook with the lessons learned from that exercise.",
                M(
                    "runs an incident response exercise every year",
                    "runs an incident response exercise every second year",
                ),
            ),
            S(
                "inc_noise",
                "Unsuccessful attempts such as pings, port scans and blocked login attempts are not Security Incidents, provided they do not result in access to Personal Data or to systems that store it.",
            ),
        ],
    ),
    (
        "Audits",
        [
            S(
                "aud_info",
                "{V} will make available to the Customer all information needed to show compliance with this Addendum, including its most recent independent audit reports, subject to confidentiality.",
            ),
            S(
                "aud_freq",
                "The Customer may audit {V}'s relevant facilities and records once in any twelve (12) month period, on reasonable written notice and during normal business hours.",
                M(
                    "twelve (12) month period",
                    "twenty-four (24) month period",
                    "interval_lengthened",
                ),
            ),
            S(
                "aud_scope",
                "An audit must not unreasonably disrupt {V}'s operations or expose the data of other customers, and the auditor must sign a confidentiality undertaking before gaining any access.",
            ),
            S(
                "aud_cost",
                "The Customer pays the reasonable costs of any audit it requests, unless the audit reveals a material breach of this Addendum, in which case {V} bears its own costs.",
            ),
            S(
                "aud_remedy",
                "The parties will agree a remediation plan for any material deficiency that an audit identifies, and {V} will implement that plan within a period that is reasonable in the circumstances.",
            ),
            S(
                "aud_regulator",
                "{V} will permit inspections that a competent supervisory authority requires, and will give the authority the same access to facilities and records that the Customer would receive.",
            ),
        ],
    ),
    (
        "Deletion and Return",
        [
            S(
                "del_end",
                "On termination of the Services, {V} will, at the Customer's choice, delete or return all Personal Data within {delete_days} days, and will certify the deletion in writing if the Customer asks.",
                M("within {delete_days} days", "within {delete_high} days", "period_lengthened"),
            ),
            S(
                "del_export",
                "Before termination the Customer can export its content in a standard, machine-readable format through the Services, and {V} offers paid assistance for migrations that are unusually large.",
            ),
            S(
                "retention",
                "{V} retains service logs and backup copies for no longer than {retention_days} days, after which they are overwritten automatically as part of the normal backup rotation cycle.",
                M("{retention_days} days", "{retention_low} days", "period_shortened"),
            ),
            S(
                "del_law",
                "{V} may keep Personal Data after termination only where the law requires, and in that case it will isolate the data, protect it as before and use it for no other purpose.",
            ),
            S(
                "del_media",
                "Storage media that held Personal Data are wiped using NIST 800-88 methods or physically destroyed before they leave a data centre or are reused for any other purpose.",
            ),
            S(
                "del_backup",
                "Deletion from backups happens through expiry rather than selective erasure, and {V} will not restore deleted Personal Data from a backup into production after the Customer's deletion request.",
            ),
        ],
    ),
    (
        "Fees, Liability and Term",
        [
            S(
                "liab_cap",
                "The total liability of {V} arising out of or in connection with this Addendum, whether in contract, tort or otherwise, is limited to twelve (12) months of fees paid or payable under the Agreement.",
                M("twelve (12) months of fees", "three (3) months of fees", "cap_reduced"),
            ),
            S(
                "liab_excl",
                "Nothing in this Addendum limits liability for fraud, wilful misconduct, death or personal injury, or any other liability that cannot be limited or excluded by applicable law.",
            ),
            S(
                "liab_indirect",
                "Neither party is liable for lost profits, loss of goodwill or any indirect or consequential damage, even if it has been advised of the possibility of that damage occurring.",
            ),
            S(
                "insurance",
                "{V} maintains cyber liability insurance with cover of at least {insurance} per claim throughout the term of the Agreement and will provide a certificate of insurance on request.",
                M("{insurance} per claim", "{insurance_low} per claim", "amount_decreased"),
            ),
            S(
                "sla_uptime",
                "{V} commits to an availability of {uptime} for the production Services, measured monthly and excluding scheduled maintenance announced at least five days in advance.",
                M(
                    "availability of {uptime}",
                    "availability of {uptime_low}",
                    "percentage_decreased",
                ),
            ),
            S(
                "sla_credit",
                "If availability falls below the commitment, the Customer receives a service credit of {credit} of the monthly fee for the affected month, applied to the next invoice.",
                M(
                    "service credit of {credit}",
                    "service credit of {credit_low}",
                    "percentage_decreased",
                ),
            ),
            S(
                "fee_payment",
                "Undisputed invoices are payable within forty-five (45) days of the invoice date, and {V} may charge interest on late payments at the lower of one percent per month and the legal maximum.",
            ),
            S(
                "term_renew",
                "The Agreement renews automatically for successive terms equal to the initial term unless either party gives written notice of non-renewal before the end of the then-current term.",
            ),
            S(
                "term_suspend",
                "{V} may suspend the Services if the Customer's use poses a security risk to the platform or to other customers, and will restore access as soon as the risk has been resolved.",
            ),
            S(
                "gov_law",
                "This Addendum is governed by the laws that govern the Agreement, and the courts named in the Agreement have exclusive jurisdiction over any dispute that arises from it.",
            ),
        ],
    ),
]

# Clauses that exist only in the new version.
EXTRAS: list[Slot] = [
    S(
        "x_special",
        "Where {V} processes biometric or other special category data, it will apply field-level encryption and restrict access to named employees approved by the Customer in advance.",
    ),
    S(
        "x_children",
        "Children's data may not be submitted to the Services unless the Customer has obtained verifiable parental consent, and {V} may delete any such data that it discovers by chance.",
    ),
    S(
        "x_continuity",
        "{V} will keep a business continuity plan covering loss of facilities, people and suppliers, and it will rehearse the plan with its leadership team before each renewal period begins.",
    ),
    S(
        "x_crypto",
        "The Customer may request a written description of the cryptographic libraries in use, and {V} will answer within a reasonable period without disclosing source code or secret material.",
    ),
    S(
        "x_ai",
        "Where {V} offers features that rely on third party language models, it will list the providers on its trust page and prohibit them from retaining or learning from prompts.",
    ),
    S(
        "x_cards",
        "{V} will not accept payment card data in free-text fields and may mask any string that resembles a card number before it is written to logs or support tickets.",
    ),
    S(
        "x_local",
        "On the Customer's request, {V} will sign a supplementary agreement required by the laws of a particular country, provided that it does not reduce the protections in this Addendum.",
    ),
    S(
        "x_staff",
        "Employees of {V} receive no standing access to message content, and any exceptional access for troubleshooting requires a ticket reference and is reviewed by the security team.",
    ),
    S(
        "x_aggregate",
        "Anonymised or aggregated statistics that cannot identify the Customer or any individual are not Personal Data, and {V} may use them to maintain and improve the Services.",
    ),
    S(
        "x_esign",
        "The parties agree that electronic signatures on this Addendum are valid, and that counterparts together constitute a single instrument for all purposes.",
    ),
]

# Candidate sections that may be inserted at position 4 of the new version.
NEW_SECTIONS: list[tuple[str, list[Slot]]] = [
    (
        "Service Levels and Support",
        [
            S(
                "n_sev1",
                "Support is available around the clock for severity one issues, and {V} will assign an engineer to begin work as soon as the Customer reports a complete outage of the Services.",
            ),
            S(
                "n_status",
                "Status updates for an open severity one issue are posted at regular intervals on the status page, which the Customer can subscribe to by email or webhook.",
            ),
            S(
                "n_maint",
                "Scheduled maintenance is performed outside peak hours in the Customer's primary region, and {V} publishes a calendar so that administrators can plan around planned downtime.",
            ),
            S(
                "n_csm",
                "A named customer success manager reviews service performance with the Customer every quarter, and the parties will agree actions to address any recurring problems.",
            ),
            S(
                "n_feature",
                "Requests for new features are handled through the product feedback portal and do not oblige {V} to deliver any specific functionality by a given date.",
            ),
        ],
    ),
    (
        "Business Continuity",
        [
            S(
                "n_rto",
                "Recovery objectives for the Services are a recovery time of four hours and a recovery point of one hour, and {V} measures its performance against them after each disaster recovery test.",
            ),
            S(
                "n_zones",
                "Production workloads are replicated across at least two availability zones, so that the loss of a single facility does not interrupt the Services or cause any loss of committed data.",
            ),
            S(
                "n_tabletop",
                "A tabletop exercise with the executive team tests decision making during a regional cloud outage, and {V} records the findings and assigns an owner to each corrective action.",
            ),
            S(
                "n_suppliers",
                "Key suppliers are assessed for resilience, and {V} maintains alternative providers for critical functions such as email delivery, payment processing and domain name resolution.",
            ),
            S(
                "n_disaster",
                "In a declared disaster {V} will communicate with the Customer through the status page and the security contact, and will give regular updates until normal operation resumes.",
            ),
        ],
    ),
    (
        "Subscription Administration",
        [
            S(
                "n_admins",
                "The Customer designates administrators who may add users, assign roles and approve integrations, and {V} treats instructions from those administrators as the Customer's own instructions.",
            ),
            S(
                "n_dormant",
                "User accounts that have not signed in for a long period are flagged in the console so that administrators can disable them and reduce the number of unused credentials.",
            ),
            S(
                "n_sso",
                "Single sign-on through SAML or OpenID Connect is available on all paid plans, and {V} will not charge extra for enforcing multi-factor authentication through the identity provider.",
            ),
            S(
                "n_keys",
                "API keys issued to integrations can be scoped to specific resources, rotated at any time and revoked immediately, and {V} shows the last time each key was used.",
            ),
            S(
                "n_contacts",
                "The Customer must keep its administrator contact details current, since {V} sends security and billing notices to those addresses and treats delivery to them as sufficient.",
            ),
        ],
    ),
]
