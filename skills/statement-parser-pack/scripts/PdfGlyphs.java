// Dumps what CardLens reads from a PDF, for run_parser.py. Output: one line per glyph or page, text as hex UTF-8.
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.apache.pdfbox.cos.*;
import org.apache.pdfbox.contentstream.operator.markedcontent.*;
import org.apache.pdfbox.pdmodel.*;
import org.apache.pdfbox.pdmodel.documentinterchange.markedcontent.PDMarkedContent;
import org.apache.pdfbox.pdmodel.encryption.InvalidPasswordException;
import org.apache.pdfbox.text.*;

public class PdfGlyphs {
    static String hex(String s) {
        StringBuilder b = new StringBuilder();
        for (byte x : s.getBytes(StandardCharsets.UTF_8)) b.append(String.format("%02x", x));
        return b.toString();
    }

    /** Glyphs of every page in top-down page coordinates. */
    static class Glyphs extends PDFTextStripper {
        final PrintStream out;
        int page = -1;
        Glyphs(PrintStream out) throws IOException { this.out = out; setSortByPosition(false); }
        @Override protected void startPage(PDPage p) throws IOException { page++; out.println("P"); super.startPage(p); }
        @Override protected void processTextPosition(TextPosition t) {
            String u = t.getUnicode() == null ? "" : t.getUnicode();
            out.println("G " + t.getXDirAdj() + " " + t.getWidthDirAdj() + " " + t.getYDirAdj() + " " + t.getFontSizeInPt() + " " + hex(u));
        }
    }

    /** Reading order with /ActualText: the first glyph of a span carries the whole text. */
    static class Reading extends PDFTextStripper {
        final ArrayDeque<PDMarkedContent> spans = new ArrayDeque<>();
        String actual = null;
        boolean first = false;
        Reading() throws IOException {
            setSortByPosition(false);
            setLineSeparator("\n");
            addOperator(new BeginMarkedContentSequenceWithProperties());
            addOperator(new BeginMarkedContentSequence());
            addOperator(new EndMarkedContentSequence());
        }
        @Override public void beginMarkedContentSequence(COSName tag, COSDictionary props) {
            PDMarkedContent m = PDMarkedContent.create(tag, props);
            spans.addFirst(m);
            actual = m.getActualText() == null ? null : m.getActualText().replace("\u00AD", "");
            if (actual != null) first = true;
            super.beginMarkedContentSequence(tag, props);
        }
        @Override public void endMarkedContentSequence() {
            if (!spans.isEmpty() && spans.removeFirst().getActualText() != null) actual = null;
            super.endMarkedContentSequence();
        }
        @Override protected void processTextPosition(TextPosition t) {
            if (actual != null) {
                try {
                    java.lang.reflect.Field f = TextPosition.class.getDeclaredField("unicode");
                    f.setAccessible(true);
                    f.set(t, first ? actual : "");
                } catch (ReflectiveOperationException e) { throw new IllegalStateException(e); }
                first = false;
            }
            super.processTextPosition(t);
        }
    }

    public static void main(String[] a) throws Exception {
        String password = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8)).readLine();
        try (PDDocument doc = PDDocument.load(new File(a[0]), password == null ? "" : password)) {
            PrintStream out = new PrintStream(new FileOutputStream(FileDescriptor.out), false, "UTF-8");
            if (doc.getNumberOfPages() > 30) { System.err.println("TOO_MANY_PAGES"); System.exit(3); }
            if (a[1].equals("positioned")) new Glyphs(out).getText(doc);
            else for (int p = 1; p <= doc.getNumberOfPages(); p++) {
                Reading r = new Reading();
                r.setStartPage(p);
                r.setEndPage(p);
                out.println("T " + hex(r.getText(doc)));
            }
            out.flush();
        } catch (InvalidPasswordException e) { System.err.println("WRONG_PASSWORD"); System.exit(2); }
    }
}
