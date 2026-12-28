// Complete, self-verifying export of one Transbase 6 database (GlobalTIS).
//
//   java -Dtb.pwd=dgs [-Dtb.port=5024] -cp tbjdbc6.jar:. TbExport <db> <outdir> [vin-table,vin-table,...]
//
// Writes, for EVERY user table in the system catalogue:
//   <outdir>/manifests/<TABLE>.tsv   all columns; blob columns hold <blob:SIZE:MD5>
//   <outdir>/blobdata/<TABLE>/<row>  raw bytes of each blob, named by 0-based row number
//   <outdir>/vin/<TABLE>.tsv         instead of manifests/ for the tables named in argument 3
//   <outdir>/export_report.tsv       table, count(*) before, rows written, blobs, columns
// -Dtb.noblobs=true writes <blob> instead of fetching blobs (the old JDBC driver cannot read them).
// The North American databases are not Unicode: each row is in the code page of its own language.
// Export them with -Dfile.encoding=ISO-8859-1 -Dtb.charset=ISO-8859-1, which keeps every byte; organize.py decodes them.
// Exits 1 if any table's written rows differ from count(*), so a short export cannot pass.
import java.io.*;
import java.math.BigInteger;
import java.security.MessageDigest;
import java.sql.*;
import java.util.*;

public class TbExport {
    static String esc(String s) {
        return s == null ? "" : s.replace("\\", "\\\\").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n");
    }

    public static void main(String[] a) throws Exception {
        Class.forName("transbase.jdbc.Driver");
        Properties p = new Properties();
        p.put("user", "tbadmin");
        p.put("password", System.getProperty("tb.pwd", ""));
        p.put("characterencoding", System.getProperty("tb.charset", "UTF-8"));
        Connection c = null;
        for (int i = 0; c == null; i++) {
            try { c = DriverManager.getConnection("jdbc:transbase://127.0.0.1:" + System.getProperty("tb.port", "5024") + "/" + a[0], p); }
            catch (Exception e) { if (i > 20) throw e; Thread.sleep(1500); }
        }
        Set<String> vin = new HashSet<>(Arrays.asList((a.length > 2 ? a[2] : "").split(",")));
        File out = new File(a[1]);
        Statement st = c.createStatement();
        LinkedHashMap<String, StringBuilder> tabs = new LinkedHashMap<>();
        ResultSet rs = st.executeQuery("select t.tname, c.cname, c.ctype, c.cpos from systable t, syscolumn c "
            + "where t.segno = c.tsegno and t.ttype in ('r','R') order by t.tname, c.cpos");
        while (rs.next()) {
            StringBuilder b = tabs.computeIfAbsent(rs.getString(1).trim(), k -> new StringBuilder());
            if (b.length() > 0) b.append(", ");
            b.append(rs.getString(2).trim()).append(':').append(rs.getString(3).trim());
        }
        rs.close();
        new File(out, "manifests").mkdirs();
        boolean bad = false, noBlobs = Boolean.getBoolean("tb.noblobs");
        PrintStream rep = new PrintStream(new File(out, "export_report.tsv"), "UTF-8");
        rep.print("TABLE\tDB_ROWS\tEXPORTED_ROWS\tBLOBS\tCOLUMNS\n");
        for (Map.Entry<String, StringBuilder> e : tabs.entrySet()) {
            String t = e.getKey();
            rs = st.executeQuery("select count(*) from \"" + t + "\"");
            rs.next();
            long want = rs.getLong(1), rows = 0, blobs = 0;
            rs.close();
            File dir = new File(out, vin.contains(t) ? "vin" : "manifests"), bdir = new File(out, "blobdata/" + t);
            dir.mkdirs();
            try (PrintStream f = new PrintStream(new BufferedOutputStream(
                    new FileOutputStream(new File(dir, t + ".tsv")), 1 << 20), false, "UTF-8")) {
                rs = st.executeQuery("select * from \"" + t + "\"");
                ResultSetMetaData md = rs.getMetaData();
                int n = md.getColumnCount();
                boolean[] isBlob = new boolean[n + 1];
                String[] types = e.getValue().toString().split(", ");
                StringBuilder r = new StringBuilder();
                int blobCols = 0;
                for (int i = 1; i <= n; i++) {
                    r.append(i > 1 ? "\t" : "").append(md.getColumnName(i));
                    int ty = md.getColumnType(i);
                    isBlob[i] = ty == Types.BLOB || ty == Types.LONGVARBINARY || ty == Types.VARBINARY || ty == Types.BINARY
                        || types[i - 1].endsWith(":blob");
                    if (isBlob[i]) blobCols++;
                }
                f.print(r.append('\n'));
                while (rs.next()) {
                    r.setLength(0);
                    for (int i = 1; i <= n; i++) {
                        if (i > 1) r.append('\t');
                        if (!isBlob[i]) { r.append(esc(rs.getString(i))); continue; }
                        if (noBlobs) { r.append("<blob>"); continue; }
                        byte[] b = rs.getBytes(i);
                        if (b == null) continue;
                        bdir.mkdirs();
                        String name = blobCols == 1 ? "" + rows : rows + "." + md.getColumnName(i);
                        try (FileOutputStream fo = new FileOutputStream(new File(bdir, name))) { fo.write(b); }
                        blobs++;
                        r.append("<blob:").append(b.length).append(':').append(String.format("%032x",
                            new BigInteger(1, MessageDigest.getInstance("MD5").digest(b)))).append('>');
                    }
                    f.print(r.append('\n'));
                    rows++;
                }
                rs.close();
                if (f.checkError()) throw new IOException("write failed for " + t);
            }
            rep.print(t + "\t" + want + "\t" + rows + "\t" + blobs + "\t" + e.getValue() + "\n");
            if (rows != want) { bad = true; System.err.println("SHORT " + t + " " + rows + "/" + want); }
        }
        rep.close();
        c.close();
        System.err.println(a[0] + ": " + tabs.size() + " tables, " + (bad ? "ROW COUNT MISMATCH" : "all row counts match"));
        System.exit(bad ? 1 : 0);
    }
}
