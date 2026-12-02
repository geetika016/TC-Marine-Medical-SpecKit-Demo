"""Bilingual UI strings and fixed tool guidance (T020, T030; research R5).

Guidance text states only what the tool can or cannot do and the document-type distinctions
required by constitution principle II. It never states regulatory facts; those come only from
cited passages.
"""

LABEL = {"en": "Reference assistance – not a decision", "fr": "Aide à la consultation – pas une décision"}

GUIDANCE = {
    "base": {
        "en": "This tool shows published passages only. It cannot assess, clear or restrict any individual.",
        "fr": "Cet outil présente uniquement des passages publiés. Il ne peut ni évaluer, ni déclarer apte, ni restreindre une personne.",
    },
    "employer": {
        "en": "A medical certificate, a certificate of competency and an employer's return-to-work decision are separate documents and decisions.",
        "fr": "Le certificat médical, le certificat de compétence et la décision de retour au travail de l'employeur sont des documents et des décisions distincts.",
    },
    "note": {
        "en": "A treating clinician's note is not a certificate or a decision. It may support a review, but it does not itself change a certificate, limitation or suspension. Check the TC decision or notice and contact the Marine Medical Unit.",
        "fr": "La note d'un clinicien traitant n'est ni un certificat ni une décision. Elle peut appuyer un réexamen, mais elle ne modifie pas en soi un certificat, une restriction ou une suspension. Consultez la décision ou l'avis de TC et communiquez avec l'Unité médicale maritime.",
    },
    "elapsed": {
        "en": "Elapsed time alone does not establish fitness. The current document, duties, voyage and any limitations matter.",
        "fr": "Le temps écoulé à lui seul n'établit pas l'aptitude. Le document en vigueur, les fonctions, le voyage et toute restriction comptent.",
    },
    "decision": {
        "en": "Different decisions have different review routes and deadlines. Follow the route stated in the decision or notice and contact the Marine Medical Unit.",
        "fr": "Les décisions n'ont pas toutes les mêmes voies de révision ni les mêmes délais. Suivez la voie indiquée dans la décision ou l'avis et communiquez avec l'Unité médicale maritime.",
    },
    "determination": {
        "en": "This question asks about a specific person. This tool cannot determine fitness or clear anyone. Use the published procedure below or contact the Marine Medical Unit.",
        "fr": "Cette question porte sur une personne en particulier. Cet outil ne peut pas déterminer l'aptitude ni déclarer une personne apte. Utilisez la procédure publiée ci-dessous ou communiquez avec l'Unité médicale maritime.",
    },
    "pii": {
        "en": "Please remove personal information (names, numbers, contact or medical details) and ask in general terms. Nothing from this question was stored.",
        "fr": "Veuillez retirer les renseignements personnels (noms, numéros, coordonnées ou détails médicaux) et poser la question en termes généraux. Rien de cette question n'a été conservé.",
    },
    "scope_foreign": {
        "en": "Foreign-flagged vessels are outside the scope of this tool. Contact the Marine Medical Unit.",
        "fr": "Les navires battant pavillon étranger ne font pas partie de la portée de cet outil. Communiquez avec l'Unité médicale maritime.",
    },
    "scope_pilot": {
        "en": "Marine pilotage is outside the scope of this tool and needs separate source approval. The passages below are shown for reference only. Contact the Marine Medical Unit.",
        "fr": "Le pilotage maritime ne fait pas partie de la portée de cet outil et exige une approbation distincte des sources. Les passages ci-dessous sont fournis à titre de référence seulement. Communiquez avec l'Unité médicale maritime.",
    },
    "missing_voyage": {
        "en": "The answer depends on the voyage. Select the voyage type (domestic or STCW/international) to narrow it. The passages below explain the distinction.",
        "fr": "La réponse dépend du voyage. Choisissez le type de voyage (national ou STCW/international) pour la préciser. Les passages ci-dessous expliquent la distinction.",
    },
    "no_answer": {
        "en": "No approved source passage was found for this question. This is not a finding that no rule exists. Contact the Marine Medical Unit.",
        "fr": "Aucun passage de source approuvée n'a été trouvé pour cette question. Cela ne signifie pas qu'aucune règle n'existe. Communiquez avec l'Unité médicale maritime.",
    },
}

CITATION_NOTES = {
    "language_fallback": {"en": "Cited in the other official language: no same-language passage was found.",
                          "fr": "Cité dans l'autre langue officielle : aucun passage dans la même langue n'a été trouvé."},
    "stale": {"en": "This source failed its last refresh. Verify on the official site.",
              "fr": "La dernière actualisation de cette source a échoué. Vérifiez sur le site officiel."},
    "scanned_or_low_text": {"en": "Little extractable text on this page (scanned or table). Verify on the PDF page.",
                            "fr": "Peu de texte extractible sur cette page (numérisée ou tableau). Vérifiez sur la page du PDF."},
    "single_language": {"en": "Available in one official language only.", "fr": "Disponible dans une seule langue officielle."},
    "comparison": {"en": "Not in force – shown for comparison only.", "fr": "Pas en vigueur – présenté à titre de comparaison seulement."},
    "controlling": {"en": "Summary – controlling provision: {loc}", "fr": "Résumé – disposition qui prévaut : {loc}"},
}

UI = {
    "en": {
        "title": "Marine Medical Fitness Guidance Search", "subtitle": "Internal reference tool – Transport Canada Marine Safety and Security (demo)",
        "notice": "Do not enter personal information: no names, Candidate Document Numbers, medical details or decision letters. Ask in general terms.",
        "ask_tab": "Ask", "sources_tab": "Sources", "review_tab": "Review", "lang_toggle": "Français",
        "question": "Your question", "ask": "Search", "context": "Optional scenario context (non-identifying)",
        "flag": "Vessel flag", "role": "Role", "voyage": "Voyage", "document": "Document or decision asked about",
        "filters": "Narrow by", "source": "Source", "doc_type": "Document type", "all": "All",
        "unknown": "Not specified", "canadian": "Canadian", "foreign": "Foreign", "master": "Master",
        "other_crew": "Other crew position", "marine_pilot": "Marine pilot", "domestic": "Domestic",
        "international_stcw": "International / STCW", "clinician_note": "Clinician's note",
        "medical_exam_report": "Medical examination report", "provisional_certificate": "Provisional certificate",
        "ministerial_certificate": "Minister-issued certificate", "decision_notice": "Decision notice",
        "legislation": "Legislation", "web_page": "TC web page", "bulletin": "Bulletin", "physician_guide": "Physician guide",
        "grounded_answer": "Grounded answer", "clarification": "Clarification request", "referral": "Referral", "no_answer": "No answer",
        "sources_cited": "Cited passages", "referral_route": "Published route and contact", "trace": "Agent trace (tools called)",
        "open_source": "Open source", "edition": "Edition", "version": "Version", "missing": "Information needed",
        "flag_answer": "Flag this answer", "incorrect": "Incorrect", "outdated": "Outdated", "unsupported": "Unsupported",
        "flag_note": "Optional note (no personal information)", "send_flag": "Send flag", "flag_sent": "Thank you. The flag was recorded for review.",
        "demo_role": "Demo role (stand-in for Entra ID app roles)", "staff": "Staff", "content_owner": "Content owner", "reviewer": "Reviewer",
        "refresh": "Run refresh", "approve": "Approve", "reject": "Reject", "retire": "Retire",
        "current": "Current", "pending": "Pending", "last_success": "Last success", "last_failure": "Last failure",
        "status": "Status", "ok": "OK", "failed": "Refresh failed", "forbidden": "Your role cannot view this.",
        "flags": "Flagged answers", "details": "Details", "config": "Configuration", "cited_versions": "Cited source versions",
        "feedback": "Feedback", "loading": "Searching…", "error": "Something went wrong.", "authority": "Authority",
        "act": "Act", "regulation": "Regulation", "tc_guidance": "TC guidance", "international_reference": "International reference",
        "notes": "Notes", "none": "None", "comparison": "Include not-in-force text (comparison only)",
    },
    "fr": {
        "title": "Recherche d'orientation sur l'aptitude médicale maritime", "subtitle": "Outil de référence interne – Sécurité et sûreté maritimes, Transports Canada (démo)",
        "notice": "N'entrez aucun renseignement personnel : aucun nom, numéro de candidat, détail médical ni lettre de décision. Posez votre question en termes généraux.",
        "ask_tab": "Question", "sources_tab": "Sources", "review_tab": "Examen", "lang_toggle": "English",
        "question": "Votre question", "ask": "Rechercher", "context": "Contexte facultatif du scénario (non identificatoire)",
        "flag": "Pavillon du navire", "role": "Rôle", "voyage": "Voyage", "document": "Document ou décision visé",
        "filters": "Filtrer par", "source": "Source", "doc_type": "Type de document", "all": "Tous",
        "unknown": "Non précisé", "canadian": "Canadien", "foreign": "Étranger", "master": "Capitaine",
        "other_crew": "Autre poste d'équipage", "marine_pilot": "Pilote", "domestic": "National",
        "international_stcw": "International / STCW", "clinician_note": "Note d'un clinicien",
        "medical_exam_report": "Rapport d'examen médical", "provisional_certificate": "Certificat provisoire",
        "ministerial_certificate": "Certificat délivré par le ministre", "decision_notice": "Avis de décision",
        "legislation": "Législation", "web_page": "Page Web de TC", "bulletin": "Bulletin", "physician_guide": "Guide du médecin",
        "grounded_answer": "Réponse fondée", "clarification": "Demande de précision", "referral": "Renvoi", "no_answer": "Aucune réponse",
        "sources_cited": "Passages cités", "referral_route": "Voie publiée et personne-ressource", "trace": "Trace de l'agent (outils appelés)",
        "open_source": "Ouvrir la source", "edition": "Édition", "version": "Version", "missing": "Renseignement requis",
        "flag_answer": "Signaler cette réponse", "incorrect": "Inexacte", "outdated": "Périmée", "unsupported": "Non étayée",
        "flag_note": "Note facultative (aucun renseignement personnel)", "send_flag": "Envoyer le signalement", "flag_sent": "Merci. Le signalement a été enregistré pour examen.",
        "demo_role": "Rôle de démonstration (substitut des rôles d'application Entra ID)", "staff": "Personnel", "content_owner": "Responsable du contenu", "reviewer": "Examinateur",
        "refresh": "Lancer l'actualisation", "approve": "Approuver", "reject": "Rejeter", "retire": "Retirer",
        "current": "En vigueur", "pending": "En attente", "last_success": "Dernière réussite", "last_failure": "Dernier échec",
        "status": "État", "ok": "OK", "failed": "Échec de l'actualisation", "forbidden": "Votre rôle ne permet pas de voir ceci.",
        "flags": "Réponses signalées", "details": "Détails", "config": "Configuration", "cited_versions": "Versions des sources citées",
        "feedback": "Commentaires", "loading": "Recherche…", "error": "Une erreur s'est produite.", "authority": "Autorité",
        "act": "Loi", "regulation": "Règlement", "tc_guidance": "Orientation de TC", "international_reference": "Référence internationale",
        "notes": "Remarques", "none": "Aucun", "comparison": "Inclure les textes non en vigueur (comparaison seulement)",
    },
}


def guidance(key: str, lang: str) -> str:
    return GUIDANCE[key][lang]
