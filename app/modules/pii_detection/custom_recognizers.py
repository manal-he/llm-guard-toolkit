try:
    from presidio_analyzer import Pattern, PatternRecognizer

    HAS_PRESIDIO = True
except ImportError:
    HAS_PRESIDIO = False


if HAS_PRESIDIO:

    class FrenchNIRRecognizer(PatternRecognizer):
        """
        Reconnaisseur pour le NIR francais (Numero de Securite Sociale).

        Format: X XX XX XXXXX XXX XX
        Exemple: 1 85 05 78006 084 20

        Structure :
        - 1 chiffre : sexe (1=homme, 2=femme)
        - 2 chiffres : annee de naissance
        - 2 chiffres : mois de naissance
        - 5 chiffres : departement + commune
        - 3 chiffres : numero d'ordre
        - 2 chiffres : cle de controle
        """

        PATTERNS = [
            Pattern(
                "NIR_PATTERN",
                r"\b[12]\s?\d{2}\s?\d{2}\s?\d{5}\s?\d{3}\s?\d{2}\b",
                0.8,
            ),
        ]

        CONTEXT = [
            "securite sociale",
            "secu",
            "NIR",
            "numero ss",
            "social security",
            "assurance maladie",
        ]

        def __init__(self):
            super().__init__(
                supported_entity="FR_NIR",
                patterns=self.PATTERNS,
                context=self.CONTEXT,
                supported_language="fr",
            )

    class MoroccanCINRecognizer(PatternRecognizer):
        """
        Reconnaisseur pour la CIN marocaine (Carte d'Identite Nationale).

        Format: XX000000 ou X000000
        Exemples: BE789012, A123456
        """

        PATTERNS = [
            Pattern(
                "CIN_PATTERN",
                r"\b[A-Z]{1,2}\d{5,6}\b",
                0.6,
            ),
        ]

        CONTEXT = [
            "CIN",
            "carte d'identite",
            "carte nationale",
            "identite nationale",
            "national identity",
        ]

        def __init__(self):
            super().__init__(
                supported_entity="MA_CIN",
                patterns=self.PATTERNS,
                context=self.CONTEXT,
                supported_language="fr",
            )

    class FrenchPhoneRecognizer(PatternRecognizer):
        """Reconnaisseur pour les numeros de telephone francais."""

        PATTERNS = [
            Pattern(
                "FR_PHONE",
                r"\b(?:(?:\+33|0033|0)\s?[1-9])(?:[\s.-]?\d{2}){4}\b",
                0.7,
            ),
        ]

        CONTEXT = ["telephone", "tel", "phone", "appeler", "numero"]

        def __init__(self):
            super().__init__(
                supported_entity="FR_PHONE",
                patterns=self.PATTERNS,
                context=self.CONTEXT,
                supported_language="fr",
            )

else:
    # Stubs quand Presidio n'est pas installe
    class FrenchNIRRecognizer:
        pass

    class MoroccanCINRecognizer:
        pass

    class FrenchPhoneRecognizer:
        pass
