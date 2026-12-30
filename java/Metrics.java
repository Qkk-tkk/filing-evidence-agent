import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;

public class Metrics {
    public static void main(String[] args) throws Exception {
        var lines = Files.readAllLines(Path.of(args[0]));
        var totals = new HashMap<String, int[]>();
        for (String line : lines.subList(1, lines.size())) {
            String[] cells = line.split(",");
            if (cells.length != 6) throw new IllegalArgumentException(line);
            String key = cells[0] + "/" + cells[1] + "/" + cells[2];
            int n = Integer.parseInt(cells[3]);
            int correct = Integer.parseInt(cells[4]);
            if (correct < 0 || correct > n) throw new IllegalArgumentException(line);
            int[] counts = totals.computeIfAbsent(key, ignored -> new int[2]);
            counts[0] += n;
            counts[1] += correct;
        }
        totals.entrySet().stream().sorted(java.util.Map.Entry.comparingByKey())
            .forEach(entry -> System.out.printf("%s %d/%d%n",
                entry.getKey(), entry.getValue()[1], entry.getValue()[0]));
    }
}
