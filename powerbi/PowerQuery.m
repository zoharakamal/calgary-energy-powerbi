// =====================================================================
// Power Query (M) for the Calgary Corporate Energy dashboard
// In Power BI Desktop: Home > Transform data > New Source > Blank Query,
// then Advanced Editor and paste ONE query block per query.
// Name each query exactly as in the header comment.
// =====================================================================


// ---------------------------------------------------------------------
// Query name: DataFolder        (Manage Parameters > New Parameter, Text)
// Set this to wherever you keep the /data folder, ending in a backslash.
// ---------------------------------------------------------------------
"C:\Users\you\Documents\calgary-energy-powerbi\data\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]


// ---------------------------------------------------------------------
// Query name: Energy
// ---------------------------------------------------------------------
let
    Source   = Csv.Document(File.Contents(DataFolder & "fact_energy.csv"),
                   [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"site_id", type text},
                   {"energy_type_id", Int64.Type},
                   {"date", type date},
                   {"consumption", type number},
                   {"consumption_gj", type number}}, "en-CA")
in
    Typed


// ---------------------------------------------------------------------
// Query name: Facility
// ---------------------------------------------------------------------
let
    Source   = Csv.Document(File.Contents(DataFolder & "dim_facility.csv"),
                   [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"site_id", type text},
                   {"facility_name", type text},
                   {"facility_address", type text},
                   {"business_unit", type text},
                   {"first_reading", type date},
                   {"last_reading", type date}}, "en-CA"),
    // Address + city lets the Map visual geocode each site
    AddLocation = Table.AddColumn(Typed, "Location",
                   each if [facility_address] = null then null
                        else [facility_address] & ", Calgary, AB, Canada", type text)
in
    AddLocation


// ---------------------------------------------------------------------
// Query name: Energy Type
// ---------------------------------------------------------------------
let
    Source   = Csv.Document(File.Contents(DataFolder & "dim_energy_type.csv"),
                   [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"energy_type_id", Int64.Type},
                   {"energy_type", type text},
                   {"energy_category", type text},
                   {"is_renewable", type logical},
                   {"native_unit", type text}})
in
    Typed


// ---------------------------------------------------------------------
// OPTIONAL Query name: Energy (live)  -- pulls straight from the API
// Use instead of the CSV route if you want scheduled refresh in the
// Power BI Service. Returns the raw (un-modelled) table; apply the same
// shaping as scripts/prepare_data.py or keep the CSV route.
// ---------------------------------------------------------------------
let
    Source  = Csv.Document(
                Web.Contents("https://data.calgary.ca/resource/crbp-innf.csv",
                    [Query = [#"$limit" = "2000000"]]),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true])
in
    Headers
