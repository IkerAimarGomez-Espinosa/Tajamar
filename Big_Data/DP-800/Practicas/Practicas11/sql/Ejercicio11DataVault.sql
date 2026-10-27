USE PracticaDataVault;
GO

INSERT INTO dbo.Stage_Ventas
    (VentaID, ClienteID, ClienteNombre, ProductoID,
     ProductoNombre, FechaVenta, Cantidad, FechaCarga, RecordSource)
VALUES
    (4, 'C02', N'Luis Pérez', 'P01', N'Teclado', '2026-10-03', 5, '2026-10-14T11:00:00', 'TIENDA');

INSERT INTO dbo.Hub_Cliente (ClienteID, FechaCarga, RecordSource)
SELECT DISTINCT s.ClienteID, s.FechaCarga, s.RecordSource
FROM dbo.Stage_Ventas AS s
WHERE NOT EXISTS (
    SELECT 1 
    FROM dbo.Hub_Cliente AS h 
    WHERE h.ClienteID = s.ClienteID
);

INSERT INTO dbo.Hub_Producto (ProductoID, FechaCarga, RecordSource)
SELECT DISTINCT s.ProductoID, s.FechaCarga, s.RecordSource
FROM dbo.Stage_Ventas AS s
WHERE NOT EXISTS (
    SELECT 1 
    FROM dbo.Hub_Producto AS h 
    WHERE h.ProductoID = s.ProductoID
);

INSERT INTO dbo.Link_Venta (VentaID, HubClienteKey, HubProductoKey, FechaCarga, RecordSource)
SELECT DISTINCT 
    s.VentaID, 
    hc.HubClienteKey, 
    hp.HubProductoKey, 
    s.FechaCarga, 
    s.RecordSource
FROM dbo.Stage_Ventas AS s
JOIN dbo.Hub_Cliente AS hc ON hc.ClienteID = s.ClienteID
JOIN dbo.Hub_Producto AS hp ON hp.ProductoID = s.ProductoID
WHERE NOT EXISTS (
    SELECT 1 
    FROM dbo.Link_Venta AS l 
    WHERE l.VentaID = s.VentaID
);

INSERT INTO dbo.Sat_Cliente (HubClienteKey, FechaCarga, ClienteNombre, RecordSource)
SELECT DISTINCT 
    hc.HubClienteKey, 
    s.FechaCarga, 
    s.ClienteNombre, 
    s.RecordSource
FROM dbo.Stage_Ventas AS s
JOIN dbo.Hub_Cliente AS hc ON hc.ClienteID = s.ClienteID
WHERE NOT EXISTS (
    SELECT 1 
    FROM dbo.Sat_Cliente AS sc 
    WHERE sc.HubClienteKey = hc.HubClienteKey 
      AND sc.FechaCarga = s.FechaCarga
);

INSERT INTO dbo.Sat_Producto (HubProductoKey, FechaCarga, ProductoNombre, RecordSource)
SELECT DISTINCT 
    hp.HubProductoKey, 
    s.FechaCarga, 
    s.ProductoNombre, 
    s.RecordSource
FROM dbo.Stage_Ventas AS s
JOIN dbo.Hub_Producto AS hp ON hp.ProductoID = s.ProductoID
WHERE NOT EXISTS (
    SELECT 1 
    FROM dbo.Sat_Producto AS sp 
    WHERE sp.HubProductoKey = hp.HubProductoKey 
      AND sp.FechaCarga = s.FechaCarga
);

INSERT INTO dbo.Sat_Venta (LinkVentaKey, FechaCarga, FechaVenta, Cantidad, RecordSource)
SELECT DISTINCT 
    lv.LinkVentaKey, 
    s.FechaCarga, 
    s.FechaVenta, 
    s.Cantidad, 
    s.RecordSource
FROM dbo.Stage_Ventas AS s
JOIN dbo.Link_Venta AS lv ON lv.VentaID = s.VentaID
WHERE NOT EXISTS (
    SELECT 1 
    FROM dbo.Sat_Venta AS sv 
    WHERE sv.LinkVentaKey = lv.LinkVentaKey 
      AND sv.FechaCarga = s.FechaCarga
);

SELECT * FROM dbo.Vista_Mart_Ventas ORDER BY VentaID;

SELECT ProductoNombre,
       SUM(Cantidad) AS UnidadesVendidas
FROM dbo.Vista_Mart_Ventas
GROUP BY ProductoNombre
ORDER BY UnidadesVendidas DESC;