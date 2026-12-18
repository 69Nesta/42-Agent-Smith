class NamespaceErrors:
    @staticmethod
    def module_not_found(e: ModuleNotFoundError) -> str:
        return (
            f"ModuleNotFoundError: No module named '{e.name}'.\n"
            "Hint: this module is not available in the execution "
            "environment.\n"
        )

    @staticmethod
    def import_error(e: ImportError) -> str:
        return f"ImportError: {e}\n"
