-- Read-only metadata. Run in target database, replace schema/table names.
-- Does not execute or change the stored procedure.
DECLARE @Schema sysname = N'HumanResource', @Table sysname = N'EmployeeOrganizationHistory';
DECLARE @ObjectId int = OBJECT_ID(QUOTENAME(@Schema)+N'.'+QUOTENAME(@Table));
SELECT DB_NAME() AS DatabaseName, SERVERPROPERTY('ProductVersion') AS ProductVersion,
       compatibility_level, is_read_committed_snapshot_on, snapshot_isolation_state_desc
FROM sys.databases WHERE database_id=DB_ID();
SELECT i.name AS IndexName,i.type_desc,i.is_unique,i.is_primary_key,i.is_disabled,
       i.has_filter,i.filter_definition,ic.key_ordinal,ic.index_column_id,ic.is_included_column,
       ic.is_descending_key,c.name AS ColumnName,ty.name AS TypeName,c.max_length,c.precision,c.scale,
       c.is_nullable,c.collation_name,cc.definition AS ComputedDefinition,cc.is_persisted
FROM sys.indexes i
JOIN sys.index_columns ic ON ic.object_id=i.object_id AND ic.index_id=i.index_id
JOIN sys.columns c ON c.object_id=ic.object_id AND c.column_id=ic.column_id
JOIN sys.types ty ON ty.user_type_id=c.user_type_id
LEFT JOIN sys.computed_columns cc ON cc.object_id=c.object_id AND cc.column_id=c.column_id
WHERE i.object_id=@ObjectId
ORDER BY i.index_id,ic.key_ordinal,ic.index_column_id;
SELECT s.name,s.auto_created,s.user_created,s.no_recompute,s.has_filter,s.filter_definition,
       p.last_updated,p.rows,p.rows_sampled,p.modification_counter
FROM sys.stats s OUTER APPLY sys.dm_db_stats_properties(s.object_id,s.stats_id) p
WHERE s.object_id=@ObjectId ORDER BY s.stats_id;
-- Optional, authorized test session only:
-- SET STATISTICS IO ON;
-- SET STATISTICS TIME ON;
-- Execute the exact approved SP with documented representative parameters.
-- SET STATISTICS TIME OFF;
-- SET STATISTICS IO OFF;
