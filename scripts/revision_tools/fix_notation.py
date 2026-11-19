from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")

# Activation reservation: a; active seconds: A_j.
t = t.replace("in this model $A$ is a", "in this model $a$ is a")
t = t.replace("$A$ the activation bytes reserved per sequence", "$a$ the activation bytes reserved per sequence")
t = t.replace("+ A + C_{\\text{comm}}(1)", "+ a + C_{\\text{comm}}(1)")
t = t.replace("+ A n + C_{\\text{comm}}(n)", "+ a n + C_{\\text{comm}}(n)")
t = t.replace("\\kv\\,n + A\\,n, \\label{eq:bdec}", "\\kv\\,n + a\\,n, \\label{eq:bdec}")
t = t.replace("$P_a$, $P_i$, $A$, $I$ & active power, idle power, active seconds, idle seconds \\\\",
              "$P_a$, $P_i$ & active and idle power (two-level model) \\\\\n    $A_j$, $I_j$ & active and idle seconds of device $j$ \\\\")

# Output-token count: N_out.
t = t.replace("for $N>1$ tokens, TPOT is $(t_N - t_1)/(N-1)$, with exactly\n$N-1$ charged decode iterations; end-to-end is $t_N - t_a$.",
              "for $N_{\\text{out}}>1$ tokens, TPOT is $(t_{N_{\\text{out}}} - t_1)/(N_{\\text{out}}-1)$, with exactly\n$N_{\\text{out}}-1$ charged decode iterations; end-to-end is $t_{N_{\\text{out}}} - t_a$.")
t = t.replace("a request asking for $N$ tokens runs exactly $N-1$ charged",
              "a request asking for $N_{\\text{out}}$ tokens runs exactly $N_{\\text{out}}-1$ charged")

# Replica count: R rather than N.
t = t.replace("E_{\\text{fleet}} = \\sum_{j=1}^{N} E_j, \\qquad",
              "E_{\\text{fleet}} = \\sum_{j=1}^{R} E_j, \\qquad")
t = t.replace("\\sum_{j=1}^{N} A_j}{\\sum_{j=1}^{N} H_j}", "\\sum_{j=1}^{R} A_j}{\\sum_{j=1}^{R} H_j}")
t = t.replace("$U_{\\text{fleet}} = \\min(1, \\sum_j A_j / (N H))$",
              "$U_{\\text{fleet}} = \\min(1, \\sum_j A_j / (R H))$")
t = t.replace("E_{\\text{fleet}} &= \\sum_{j=1}^{N} E_j, \\qquad U_{\\text{fleet}} = \\min\\!\\left(1, \\frac{\\sum_j A_j}{N H}\\right)",
              "E_{\\text{fleet}} &= \\sum_{j=1}^{R} E_j, \\qquad U_{\\text{fleet}} = \\min\\!\\left(1, \\frac{\\sum_j A_j}{R H}\\right)")

# Notation additions for output tokens and replica count.
t = t.replace("$n$, $C$, $c_{\\max}$ & sequences in a decode batch, sum of their contexts, largest context \\\\",
              "$n$, $C$, $c_{\\max}$ & sequences in a decode batch, sum of their contexts, largest context \\\\\n    $N_{\\text{out}}$, $R$ & requested output tokens, number of replicas \\\\")

p.write_text(t, encoding="utf-8")
print("notation fixed")
