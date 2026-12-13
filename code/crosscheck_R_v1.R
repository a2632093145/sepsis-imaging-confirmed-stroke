# R 4.6 独立复算（第二语言核对）
suppressMessages({library(arrow); library(jsonlite)})
BASE <- "."
rd <- function(f) read_parquet(file.path(BASE, "data", f))

am <- rd("analysis_mimic.parquet")
mo <- rd("outcome_mortality.parquet")
ps <- rd("psm_matched.parquet")
lm <- rd("landmark.parquet")
rp <- rd("radiology_pos_v3.parquet")

out <- list()

# 1 队列与 ICD 结局
out$cohort_n <- nrow(am)
out$icd_stroke <- sum(am$cva, na.rm = TRUE)
out$icd_prev_pct <- round(100 * mean(am$cva, na.rm = TRUE), 2)

# 2 死亡
out$deaths <- sum(mo$hospital_expire_flag, na.rm = TRUE)
out$death_prev_pct <- round(100 * mean(mo$hospital_expire_flag, na.rm = TRUE), 2)

# 3 影像阳性报告
out$radiology_positives <- sum(!is.na(rp$trig))

# 4 PSM
t <- table(ps$grp, ps$died)
a <- t["1","1"]; b <- sum(t["1",]); c0 <- t["0","1"]; d <- sum(t["0",])
orr <- (a/(b-a))/(c0/(d-c0))
se <- sqrt(1/a + 1/(b-a) + 1/c0 + 1/(d-c0))
out$psm_pairs <- min(b, d)
out$psm_death_stroke <- a; out$psm_n_stroke <- b
out$psm_death_ctrl <- c0;  out$psm_n_ctrl <- d
out$psm_or <- round(orr, 3)
out$psm_ci <- round(exp(log(orr) + c(-1,1)*1.96*se), 3)
out$psm_chisq_p <- round(suppressWarnings(chisq.test(t))$p.value, 4)

# 5 地标
t2 <- table(lm$stroke_lm, lm$died_lm)
a2 <- t2["1","1"]; b2 <- sum(t2["1",]); c2 <- t2["0","1"]; d2 <- sum(t2["0",])
orr2 <- (a2/(b2-a2))/(c2/(d2-c2))
se2 <- sqrt(1/a2 + 1/(b2-a2) + 1/c2 + 1/(d2-c2))
out$lm_n <- nrow(lm); out$lm_exposed <- b2
out$lm_mort_exp_pct <- round(100*a2/b2, 1)
out$lm_mort_ctrl_pct <- round(100*c2/d2, 1)
out$lm_or <- round(orr2, 3)
out$lm_ci <- round(exp(log(orr2) + c(-1,1)*1.96*se2), 3)

# 6 交叉核对：ICD vs 影像（若存在）
f <- file.path(BASE, "data", "outcome_imaging.parquet")
if (file.exists(f)) {
  oi <- read_parquet(f)
  ct <- table(oi$cva, oi$cva_img)
  out$crosstab_icd_vs_img <- as.list(as.data.frame.matrix(ct))
  if (all(c("1","1") %in% rownames(ct)) && all(c("0","1") %in% colnames(ct)))
    out$pct_icd_with_img <- round(100*ct["1","1"]/sum(ct["1",]), 1)
}

write_json(out, file.path(BASE, "results", "90_R_crosscheck.json"),
           auto_unbox = TRUE, pretty = TRUE)
cat("R cross-check written\n")
