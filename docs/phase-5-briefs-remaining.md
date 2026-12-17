# TriQuery · Situation briefs I21–I35

Use one situation at a time. Write independently in the order on the
[authoring card](contributor-card.md). Keep hidden material private.

## Round 6

**I21 · Auth · dev**

Your app uses Supabase Auth for phone sign-in. Some users need the one-time login code read aloud in an automated phone call to their registered number.

**I22 · Database · dev**

Your team receives an Excel workbook with several worksheets. You want to import one named sheet directly from the original .xlsx file into a Supabase table using the Dashboard.

**I23 · Storage · dev**

Your app serves photographs from Supabase Storage. You want Storage to add a visible logo watermark when delivering each photo while keeping the original file unchanged.

**I24 · Auth · test**

Visitors should be able to try your app before sharing an email address or phone number. Each visitor needs a signed-in session of their own during the trial.

## Round 7

**I25 · Database · test**

Your database already has a routine for recording changes to orders. You want it to run automatically after each order row is updated, regardless of which app made the change.

**I26 · Storage · test**

Your gallery stores full-size photos in a public bucket. You want to display smaller versions at a specified width without uploading a separate copy of each photo.

**I27 · Edge Functions · test**

You have deployed an Edge Function that checks for pending work. It needs to run every minute even when nobody has the app open.

**I28 · Auth · test**

A signed-in user wants to add GitHub as another way to sign in. Their GitHub email differs from their current account email, and they want to keep the same app account.

## Round 8

**I29 · Database · test**

Each product row contains a JSON document with nested supplier details. You want a database query to return the supplier name as plain text for each product.

**I30 · Storage · test**

Someone accidentally overwrote a file in a bucket that was already keeping earlier versions. You want a specific older version to become the current file again.

**I31 · Edge Functions · test**

Your hosted Edge Function processes large files in memory. You need to know the maximum memory available to it so you can size the workload.

**I32 · Auth · test**

Your team is reviewing the history of user sign-ins. You need to identify which action in the Supabase Auth audit log represents a sign-in attempt.

## Round 9

**I33 · Database · test**

Several reports repeat the same complex SQL query. You want to give that query a reusable name and have each report reflect the latest underlying data when it runs.

**I34 · Database · test**

An accidental update affected one table in your hosted Supabase database. You need to recover just that table from a backup at a specific time before the mistake while keeping later changes to other tables intact.

**I35 · Edge Functions · test**

You have a new release of a hosted Edge Function. You want Supabase to send 10% of requests at its existing URL to the new version while the remaining requests still reach the previous version.
