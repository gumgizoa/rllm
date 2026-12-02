## Title: Default font size variable for UI fonts ## Description: Qutebrowser lets users set a default font family, but there’s no single place to set a default font size. This forces users to repeat the same size across many font settings and to update them individually whenever they want a larger or smaller UI font. ## Actual behavior: Changing the desired size requires editing multiple individual font options. ## Expected behavior: Any font setting whose value includes default_family should resolve to the configured family and size.

## Requirements

- Compatibility with `default_family` must be maintained, allowing font settings to combine both a default size placeholder and the `default_family` placeholder.
