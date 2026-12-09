# Versioned LLM Pricing

Pricing files are operator inputs. The project never guesses a model price from
provider marketing pages or subscription assumptions.

Schema version 2 requires:

- a table-level `source` and `retrieved_at`;
- a provider, source, and effective date for every model entry;
- prices per one million input and output tokens;
- `USD` as the explicit cost currency.

Model keys use `provider:model` so a model name from one provider cannot be
silently priced with another provider's values.

If a provider/model has no explicit entry, evaluation reports
`cost_status=INCOMPLETE`, `total_cost_usd=null`, and the missing model key. It
does not use zero as a placeholder.
