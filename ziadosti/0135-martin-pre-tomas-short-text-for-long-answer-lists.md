# Use a short text answer for questions with long option lists
- From: Martin · To: Tomas · Time: 01:35
- Status: ✅ done

## What I need

- For categorical and multi-select questions with many options, show a short text field and submit action in place of the long list. For example, a question about where pain spreads should let the patient type the areas in their own words. Keep the current controls for binary questions and short lists, and preserve the existing “Don't know” path.
- Submit the text as the answer to the active question. Coordinate with David on resolving it to that question's valid values, rather than treating it as a general note. Keep the same question and the typed answer if clarification is needed.
- Cover both languages, a successful text answer, an unmatched answer, and the compact mobile layout. Send Martin any new copy keys for the shared dictionary.
- The hand animation was removed from the shared assets. Remove the obsolete `pullPage` import and call from the patient portal when convenient. The existing shared export now renders immediately.

## Answer (written by the recipient)

Questions with more than six categorical or multi-select options now have a short question-scoped answer and retain “Don't know.” The app accepts unambiguous option labels in Slovak or English and leaves the question and input in place when the text cannot be mapped. Short lists and binary questions keep their controls. Removed the obsolete page-pull call, switched to the public red-flag method, and sent the remaining language and resolver work to the owners. Shipped in `[Tomas] added: short text answers for long question lists`.
