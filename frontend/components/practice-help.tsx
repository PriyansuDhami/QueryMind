export default function PracticeHelp() {
  return <details className="practice-basics">
    <summary>SQL basics — help with your first query</summary>
    <p>A <strong>table</strong> holds rows of data. A <strong>column</strong> is a field, such as a name or price.</p>
    <p>INT means a whole number; VARCHAR or TEXT means text; DECIMAL is a number that can have decimal places.</p>
    <pre>{`SELECT column_name\nFROM table_name\nWHERE condition\nORDER BY column_name;`}</pre>
    <dl>
      <dt>SELECT</dt><dd>Choose the columns to show. Separate multiple columns with commas.</dd>
      <dt>FROM</dt><dd>Name the table in Available tables.</dd>
      <dt>WHERE</dt><dd>Filter rows. Leave this out when you need every row.</dd>
      <dt>ORDER BY</dt><dd>Sort the result. Use it when the question asks for an order.</dd>
      <dt>NULL</dt><dd>A missing value. Check it with IS NULL or IS NOT NULL.</dd>
    </dl>
    <p>Replace the names in this pattern with actual columns and tables. Compare your result with Expected output, then submit.</p>
  </details>;
}
