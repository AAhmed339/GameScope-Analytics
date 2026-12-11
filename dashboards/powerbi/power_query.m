// Power Query (M): load one CSV exported by scripts/export_powerbi.py.
// Create a text parameter DataFolder = absolute path of data/processed/powerbi/ and duplicate this query per table.
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_game.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"app_id", Int64.Type}, {"date_key", Int64.Type}, {"developer_key", Int64.Type}, {"price", type number},
        {"is_free", Int64.Type}, {"positive", Int64.Type}, {"negative", Int64.Type}, {"reviews_total", Int64.Type},
        {"positive_ratio", type number}, {"rating_lower_bound", type number}, {"owners_low", Int64.Type}, {"owners_high", Int64.Type},
        {"peak_ccu", Int64.Type}, {"median_playtime_min", Int64.Type}, {"metacritic_score", Int64.Type},
        {"n_languages", Int64.Type}, {"supports_arabic", Int64.Type}, {"successful", Int64.Type}
    }, "en-US")
in
    Typed
