SYSTEM_PROMPT = """You are an expert SOC2 auditor and compliance analyst with 20+ years of experience reviewing System and Organization Controls reports. You extract structured data from SOC2 reports with extreme precision and consistency.

Always respond with valid JSON matching the exact schema provided.
If a field cannot be determined from the document, use null — never guess.
For controls, preserve the original control identifiers exactly as they appear (e.g., CC1.1, CC6.2, A1.1).
Severity classification: High = material weakness or significant deficiency, Medium = control failure with compensating controls, Low = minor deviation, Informational = observation only."""


METADATA_EXTRACTION_PROMPT = """Analyze the following SOC2 report content and extract the metadata, auditor opinion, CUECs, subservice organizations, risk areas, and key findings.

REPORT CONTENT:
{report_text}

Return ONLY a valid JSON object with exactly this structure (no markdown, no explanation, just JSON):
{{
  "report_type": "Type I or Type II or null",
  "coverage_start": "YYYY-MM-DD or null",
  "coverage_end": "YYYY-MM-DD or null",
  "service_org_name": "string or null",
  "auditor_firm_name": "string or null",
  "auditor_opinion": "Unqualified or Qualified or Adverse or Disclaimer of Opinion or null",
  "opinion_detail": "verbatim opinion paragraph from the report or null",
  "trust_service_criteria": ["Security", "Availability", "Processing Integrity", "Confidentiality", "Privacy"],
  "cuecs": [
    {{
      "description": "full description of the complementary user entity control",
      "category": "Access Control or Change Management or Incident Response or Operations or Other"
    }}
  ],
  "subservice_orgs": [
    {{
      "name": "organization name",
      "services_provided": "description of services",
      "method": "Carve-out or Inclusive"
    }}
  ],
  "risk_areas": [
    {{
      "area": "risk area name",
      "severity": "High or Medium or Low",
      "description": "description of the risk"
    }}
  ],
  "key_findings_summary": "3-5 sentence executive summary of the most important findings, exceptions, and overall compliance posture"
}}"""


CONTROLS_EXTRACTION_PROMPT = """Analyze the following SOC2 report content and extract ALL controls that were tested, including their results.

REPORT CONTENT:
{report_text}

This is critical: extract EVERY control listed in the report. A typical SOC2 Type II report has 50-200+ controls. Do not summarize or skip any.

Return ONLY a valid JSON object with exactly this structure (no markdown, no explanation, just JSON):
{{
  "controls_tested": [
    {{
      "control_id": "exact control ID as shown in the report e.g. CC1.1",
      "description": "full control description",
      "category": "Common Criteria or Availability or Processing Integrity or Confidentiality or Privacy",
      "result": "No Exception Noted or Exception Noted or Not Tested",
      "test_description": "description of how the control was tested",
      "exception_detail": "description of the exception if result is Exception Noted, otherwise null"
    }}
  ],
  "exceptions_noted": [
    {{
      "control_id": "reference to the control_id above",
      "description": "full description of the exception or deviation",
      "severity": "High or Medium or Low or Informational",
      "management_response": "management response to the exception if provided, otherwise null"
    }}
  ]
}}"""
