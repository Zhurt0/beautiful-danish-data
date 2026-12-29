/* datamark_old_names.sas: Datamark's files under the names older code reads. old_columns.csv says for every column where it comes from, and whether that is
   documented by Statistics Denmark or guessed, and from what. Nothing is drawn: every value is copied, recoded or counted.
   Made by make_old_names.py (in the repository of Datamark): do not change this file by hand.
   None of the older file names is on Statistics Denmark's list of registers today. Use this to run old code here; write new code on today's names.
   Write to a folder of your own, never into Datamark's.
   No file is made for a year before 2008. A column that cannot be filled in a year is left out and named in the log; it is there but empty
   only where the real one is known to end (C_STATUS, C_TYPE and ARBGNR after 2007, DISCOALLE_INDK after 2009, and columns that DST's list ends before 2008).
   NOT RUN IN SAS: there is no SAS here. It is made from the same table as the Stata and R versions, which were run and agree.
   Run datamark_import.sas first (it fills the library raw). Then fill in the lines below and submit.
     %old_file(indh, 2009, 2013);            one table per year, old.indh2009 ..., and the stack old.indhv with indhsourceyear
     %old_file(personer, 2008, 2018);        the stack old.personer, with aar as text
     %old_file(ftdb_father, 2025, 2025);     one table
     %old_file(idap, 2008, 2012, view=upd01);          the stack old.idapupd01v with idapupd01sourceyear, as the updated views of older projects
     %old_file(bef, 2010, 2011, empty=CPRTYPE CPRTJEK);   empty text columns for code that only drops them by name; Datamark does not have them.
                                             With this option any other yearly file of today (kraf, lmdb ...) can be named too
   Files: indh indk formue personer familie fam efamdata persondata idapall uddany _udd grund dode lpr_pop lpradm lpr_indlaeggelser_ lpr_diagnoser lprdiag lprdiagupd lprpop lpradmdiag ftdb_father ftdb_mother mfrmorfar bef udda idap idan idas ind ras bfl real pensform firm fire akm lpr_diag ejvk ejer formejer ejsa bol ftdb fida ofre kvindeboern fertilitet psykadm lpsyadm vars fui urte urtepers irte irtepers idapall5 uddaupd indupd
   What datamark_import.sas declares as text stays text here, also under an older name: KOM and REG (BKOM, KOMNR) and PSOC_STATUS_KODE (JOB_P_SOCIO_KODE).
   The Stata and R versions have numbers there, as Datamark's Stata files do. PSTILL is a number in all three. */
%let dm_edu = C:\datamark\education\csv;    /* folder with audd_klassifikation.csv and udd_klassifikation.csv, the education tables */
%let dm_months = number;                     /* text: HFPRIA, ALMPRIA and EKPRIA as text without leading zeros */
libname old 'C:\datamark\old';              /* an existing, empty folder */
options mprint;

/* the education tables: code, months of 2015, 8-digit code */
data work.dm_audd;
  infile "&dm_edu\audd_klassifikation.csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length AUDD 8 ATEXT ENGELSK $200 PRIA KOMP 8 HOVEDOMRAADE_DETALJERET FAGOMRAADE_UNDER UDDANNELSESTYPE_UNDER UDDANNELSESNIVEAU ISCED_P ISCED_F $8
    AFSP1E 8 AFSP4E $8 PRIA_2015 MARK 8;
  input AUDD ATEXT $ ENGELSK $ PRIA KOMP HOVEDOMRAADE_DETALJERET $ FAGOMRAADE_UNDER $ UDDANNELSESTYPE_UNDER $ UDDANNELSESNIVEAU $ ISCED_P $ ISCED_F $
    AFSP1E AFSP4E $ PRIA_2015 MARK;
  if MARK = 1 then AFSP1E = .;      /* seven codes younger than the table: no official 8-digit code */
  keep AUDD AFSP1E PRIA_2015;
run;
data work.dm_udd;
  infile "&dm_edu\udd_klassifikation.csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length UDD 8 TEXT ENGELSK $200 PRIO 8 HOVEDOMRAADE_DETALJERET FAGOMRAADE_UNDER UDDANNELSESTYPE_UNDER UDDANNELSESNIVEAU ISCED_P ISCED_F $8
    OMR MINI TP L UNDERVISNINGSSPROG FSP1E 8;
  input UDD TEXT $ ENGELSK $ PRIO HOVEDOMRAADE_DETALJERET $ FAGOMRAADE_UNDER $ UDDANNELSESTYPE_UNDER $ UDDANNELSESNIVEAU $ ISCED_P $ ISCED_F $
    OMR MINI TP L UNDERVISNINGSSPROG FSP1E;
  keep UDD FSP1E;
run;

%macro dm_family(y);      /* one row per family of BEF, with its children counted by age */
proc sql;
  create table work.dm_family as select FAMILIE_ID,
    max(case when PLADS=1 then FAMILIE_TYPE end) as FAMILIE_TYPE, max(ANTPERSF) as ANTPERSF, max(ANTBOERNF) as ANTBOERNF,
    max(case when PLADS=1 then KOM else ' ' end) as KOM, max(case when PLADS=1 then PNR else ' ' end) as HOVEDPERSON, max(case when PLADS=2 then PNR else ' ' end) as PAPNR,
    max(case when PLADS=3 then ALDER end) as ALDAELDST, min(case when PLADS=3 then ALDER end) as ALDYNGST,
    max(case when PLADS=3 and ALDER<18 then ALDER end) as OLD17, min(case when PLADS=3 and ALDER<18 then ALDER end) as YOUNG17,
    sum(PLADS=3 and ALDER<18) as KIDS17, sum(PLADS ne 3 or ALDER<18) as PERS17
    %do k=0 %to 24; , sum(PLADS=3 and ALDER=&k) as ANTB%sysfunc(putn(&k,z2.)) %end;
  from raw.BEF&y.12 group by FAMILIE_ID;
quit;
%mend;

%macro dm_mainjob(y);     /* one row per person: types H, A, S, M; of two, the one that fits the primary status */
proc sql;
  create table work.dm_job as select n.*, ((n.TYPE_2008 ne 'H') ne (input(p.PSOC_STATUS_KODE, 8.) in (110,112,120))) as wrong
  from raw.IDAN&y as n inner join raw.IDAP&y as p on n.PNR=p.PNR where n.TYPE_2008 in ('H','A','S','M')
  order by n.PNR, wrong, n.LBNR, n.TYPE_2008;
quit;
data work.dm_job; set work.dm_job; by PNR; if first.PNR; drop wrong; run;
%mend;

%macro old_indh(y, src);
proc sql;
  create table old.indh&y as select i.*
    %if (&y >= 2010 and &y <= 2013) %then %do; , k.DISCO08_ALLE_INDK_13 as DISCO08_ALLE_INDK %end;
    , i.EJENDOMSVURDERING as KOEJD_NY05
    %if (&y >= 2010 and &y <= 2013) %then %do; , k.DISCO08_ALLE_INDK_13 as DISCOK %end;
    , b.FOED_DAG as FODTDATO
  from raw.IND&src.12 as i
    left join raw.AKM&src.12 as k on i.PNR=k.PNR
    left join raw.BEF&src.12 as b on i.PNR=b.PNR;
quit;
%mend;

%macro old_indk(y, src);
proc sql;
  create table old.indk&y as select i.*
    %if (&y >= 2010 and &y <= 2013) %then %do; , k.DISCO08_ALLE_INDK_13 as DISCO08_ALLE_INDK %end;
    , i.EJENDOMSVURDERING as KOEJD_NY05
    %if (&y >= 2010 and &y <= 2013) %then %do; , k.DISCO08_ALLE_INDK_13 as DISCOK %end;
    , b.FOED_DAG as FODTDATO
  from raw.IND&src.12 as i
    left join raw.AKM&src.12 as k on i.PNR=k.PNR
    left join raw.BEF&src.12 as b on i.PNR=b.PNR;
quit;
%mend;

%macro old_formue(y, src);
proc sql;
  create table old.formue&y as select i.PNR as dm_key
    , i.PNR as PNR
    , i.BANKAKT as BANKAKT
    , i.KURSAKT as KURSAKT
  from raw.IND&src.12 as i;
  alter table old.formue&y drop dm_key;
quit;
%mend;

%macro old_personer(y, src);
proc sql;
  create table old.personer&y as select b.PNR as dm_key
    , b.PNR as PNR
    , put(&y, 4.) as AAR length=4
    , b.KOEN as KOEN
    , b.ALDER as ALDER
    , b.FOED_DAG as FOED_DAG
    , b.CIVST as CIVST
    , b.CIV_VFRA as CIV_VFRA
    , b.KOM as KOM
    , b.REG as REG
    , b.STATSB as STATSB
    , b.IE_TYPE as IE_TYPE
    , b.OPR_LAND as OPR_LAND
    , b.FAMILIE_ID as FAMILIE_ID
    , b.FAMILIE_TYPE as FAMILIE_TYPE
    , b.PLADS as PLADS
    , b.FAMILIE_ID as FAMILIE_NR
    , b.E_FAELLE_ID as FAELLE_NR
    , b.AEGTE_ID as AEGTE_NR
    , b.MOR_ID as MOR_NR
    , b.FAR_ID as FAR_NR
    , b.KOM as BKOM
    , . as C_STATUS
    , . as C_TYPE
  from raw.BEF&src.12 as b;
  alter table old.personer&y drop dm_key;
quit;
%mend;

%macro old_familie(y, src);
%dm_family(&src);
proc sql;
  create table old.familie&y as select f.FAMILIE_ID as dm_key
    , put(&y, 4.) as AAR length=4
    , f.FAMILIE_ID as FAMILIE_ID
    , f.FAMILIE_ID as FAMILIE_NR
    , f.HOVEDPERSON as HOVEDPERSON
    , f.PAPNR as PAPNR
    , f.ANTBOERNF as ANTBOERNF
    , f.ANTPERSF as ANTPERSF
    , f.ALDAELDST as ALDAELDST
    , f.ALDYNGST as ALDYNGST
    , f.KIDS17 as C_ANTBOERNF
    , f.PERS17 as C_ANTPERSF
    , f.OLD17 as C_ALDAELDST
    , f.YOUNG17 as C_ALDYNGST
  from work.dm_family as f;
  alter table old.familie&y drop dm_key;
quit;
%mend;

%macro old_fam(y, src);
%dm_family(&src);
proc sql;
  create table old.fam&y as select f.FAMILIE_ID as dm_key
    , f.FAMILIE_ID as FAMILIE_ID
    , f.FAMILIE_TYPE as FAMILIE_TYPE
    , f.ANTBOERNF as ANTBOERNF
    , f.ANTPERSF as ANTPERSF
    , %if &y=2016 %then %do; input(f.KOM, 8.) as KOM %end; %else %do; f.KOM as KOM %end;
    , f.HOVEDPERSON as HOVEDPERSON
    , f.PAPNR as PAPNR
    %if (&y >= 2008 and &y <= 2015) or (&y >= 2018 and &y <= 2018) %then %do; , f.ALDAELDST as ALDAELDST %end;
    %if (&y >= 2008 and &y <= 2015) or (&y >= 2018 and &y <= 2018) %then %do; , f.ALDYNGST as ALDYNGST %end;
    %if (&y >= 2016 and &y <= 2017) %then %do; , f.ALDAELDST as ALDALDBF %end;
    %if (&y >= 2016 and &y <= 2017) %then %do; , f.ALDYNGST as ALDYNGBF %end;
    , f.ANTB00 as ANTB00
    , f.ANTB01 as ANTB01
    , f.ANTB02 as ANTB02
    , f.ANTB03 as ANTB03
    , f.ANTB04 as ANTB04
    , f.ANTB05 as ANTB05
    , f.ANTB06 as ANTB06
    , f.ANTB07 as ANTB07
    , f.ANTB08 as ANTB08
    , f.ANTB09 as ANTB09
    , f.ANTB10 as ANTB10
    , f.ANTB11 as ANTB11
    , f.ANTB12 as ANTB12
    , f.ANTB13 as ANTB13
    , f.ANTB14 as ANTB14
    , f.ANTB15 as ANTB15
    , f.ANTB16 as ANTB16
    , f.ANTB17 as ANTB17
    , f.ANTB18 as ANTB18
    , f.ANTB19 as ANTB19
    , f.ANTB20 as ANTB20
    , f.ANTB21 as ANTB21
    , f.ANTB22 as ANTB22
    , f.ANTB23 as ANTB23
    , f.ANTB24 as ANTB24
  from work.dm_family as f;
  alter table old.fam&y drop dm_key;
quit;
%mend;

%macro old_efamdata(y, src);
%dm_family(&src);
proc sql;
  create table old.efamdata&y as select b.PNR as dm_key
    , b.PNR as PNR
    , b.FAMILIE_ID as FAMILIE_ID
    , b.PLADS as PLADS
    , b.FAMILIE_TYPE as FAMILIE_TYPE
    , b.E_FAELLE_ID as EFALLE
    , f.ANTB00 as ANTB00
    , f.ANTB01 as ANTB01
    , f.ANTB02 as ANTB02
    , f.ANTB03 as ANTB03
    , f.ANTB04 as ANTB04
    , f.ANTB05 as ANTB05
    , f.ANTB06 as ANTB06
    , f.ANTB07 as ANTB07
    , f.ANTB08 as ANTB08
    , f.ANTB09 as ANTB09
    , f.ANTB10 as ANTB10
    , f.ANTB11 as ANTB11
    , f.ANTB12 as ANTB12
    , f.ANTB13 as ANTB13
    , f.ANTB14 as ANTB14
    , f.ANTB15 as ANTB15
    , f.ANTB16 as ANTB16
    , f.ANTB17 as ANTB17
  from raw.BEF&src.12 as b
    left join work.dm_family as f on b.FAMILIE_ID=f.FAMILIE_ID;
  alter table old.efamdata&y drop dm_key;
quit;
%mend;

%macro old_persondata(y, src);
proc sql;
  create table old.persondata&y as select p.PNR as dm_key
    , p.PNR as PNR
    , p.ERHVER as ERHVER
    , p.ERHVER79 as ERHVER79
    , p.ARLEDGR_NETTO as ARLEDGR
    , p.SAMLET_SMALT_LOEN_BELOEB as LONIND
    , b.ALDER as ALDER
    , b.KOEN as KOEN
    , b.CIVST as CIVST
    , b.FOED_DAG as FODTDATO
    , b.KOM as BKOM
    , b.IE_TYPE as IETYPE
  from raw.IDAP&src. as p
    left join raw.BEF&src.12 as b on p.PNR=b.PNR;
  alter table old.persondata&y drop dm_key;
quit;
%mend;

%macro old_idapall(y, src);
%dm_mainjob(&src);
proc sql;
  create table old.idapall&y as select p.PNR as dm_key
    , p.PNR as PNR
    , put(&y, 4.) as AAR length=4
    , b.KOEN as KOEN
    , b.ALDER as ALDER
    , b.FOED_DAG as FOED_DAG
    , b.KOM as KOM
    , b.IE_TYPE as IE_TYPE
    , b.OPR_LAND as OPR_LAND
    , b.AEGTE_ID as AEGTE_NR
    , u.HFAUDD as HFAUDD
    , u.HF_VFRA as HF_VFRA
    , u.UDD as UDD
    , u.IG_VFRA as IG_VFRA
    , u.IGINSTNR as IGINSTNR
    , u.ALMAUDD as ALMAUDD
    , u.ERHAUDD as ERHAUDD
    , %if &dm_months=text %then %do; case when e16.PRIA_2015 is missing then ' ' else put(case when &y <= 2011 and e16.PRIA_2015 > 0 then e16.PRIA_2015-12 else e16.PRIA_2015 end, 3. -l) end as HFPRIA length=3 %end; %else %do; case when &y <= 2011 and e16.PRIA_2015 > 0 then e16.PRIA_2015-12 else e16.PRIA_2015 end as HFPRIA %end;
    , n.TYPE_2008 as TYPE
    , n.SMALT_LOEN_BELOEB as JOBLON
    , n.SMAL_TIMELOEN as TIMELON
    , n.ATP_BELOEB as JOBATP
    , ' ' as ARBGNR length=8
    , n.CVRNR as CVRNR
    , n.LBNR as LBNR
    , s.KOM as AKOM
    , p.ERHVER as ERHVER
    , p.ERHVER79 as ERHVER79
    , p.ATPXX as ATPXX
    , p.ARLEDGR_NETTO as ARLEDGR
    , p.SAMLET_SMALT_LOEN_BELOEB as LONIND
    , case input(p.PSOC_STATUS_KODE, 8.) when 110 then 12 when 112 then 11 when 120 then 20 when 131 then 31 when 132 then 32 when 133 then 34 when 134 then 35 when 135 then 36 when 136 then 37 when 200 then 40 when 311 then 45 when 312 then 57 when 313 then 46 when 314 then 52 when 315 then 41 when 316 then 42 when 317 then 43 when 318 then 95 when 319 then 97 when 320 then 49 when 411 then 93 when 412 then 50 when 413 then 56 when 414 then 92 when 415 then 94 when 511 then 91 when 512 then 96 when 513 then 90 else . end as PSTILL
    %if (&y >= 2008 and &y <= 2009) %then %do; , ' ' as DISCO08_ALLE_INDK length=8 %end;
    %if (&y >= 2010 and &y <= 2013) %then %do; , k.DISCO08_ALLE_INDK_13 as DISCO08_ALLE_INDK %end;
    %if (&y >= 2010 and &y <= 2013) %then %do; , ' ' as DISCOALLE_INDK length=8 %end;
    , i.LOENMV as LOENMV
    , i.ERHVERVSINDK_GL as ERHVERVSINDK_GL
  from raw.IDAP&src. as p
    left join raw.BEF&src.12 as b on p.PNR=b.PNR
    left join raw.UDDA&src.09 as u on p.PNR=u.PNR
    left join work.dm_job as n on p.PNR=n.PNR
    left join raw.AKM&src.12 as k on p.PNR=k.PNR
    left join raw.IND&src.12 as i on p.PNR=i.PNR
    left join raw.IDAS&src. as s on n.LBNR=s.LBNR
    left join work.dm_audd as e16 on u.HFAUDD=e16.AUDD;
  alter table old.idapall&y drop dm_key;
quit;
%mend;

%macro old_uddany(y, src);
proc sql;
  create table old.uddany&y as select u.*
    %if (&y >= 2008 and &y <= 2014) %then %do; , %if &dm_months=text %then %do; case when e0.PRIA_2015 is missing then ' ' else put(case when &y <= 2011 and e0.PRIA_2015 > 0 then e0.PRIA_2015-12 else e0.PRIA_2015 end, 3. -l) end as HFPRIA length=3 %end; %else %do; case when &y <= 2011 and e0.PRIA_2015 > 0 then e0.PRIA_2015-12 else e0.PRIA_2015 end as HFPRIA %end; %end;
    %if (&y >= 2008 and &y <= 2014) %then %do; , e1.AFSP1E as HFFSP %end;
    %if (&y >= 2008 and &y <= 2015) %then %do; , e2.FSP1E as IGFSP %end;
    , u.HFAUDD as HFUDD
    , u.ALMAUDD as ALMUDD
    , u.ERHAUDD as EKUDD
    , u.UDD as IGUDD
    , u.IGINSTNR as IGINS
  from raw.UDDA&src.09 as u
    left join work.dm_audd as e0 on u.HFAUDD=e0.AUDD
    left join work.dm_audd as e1 on u.HFAUDD=e1.AUDD
    left join work.dm_udd as e2 on u.UDD=e2.UDD;
quit;
%mend;

%macro old__udd(y, src);
proc sql;
  create table old._udd&y as select u.*
    , put(&y, 4.) as AAR length=4
    , u.UDD as IGUDD
  from raw.UDDA&src.09 as u;
quit;
%mend;

%macro old_grund(y, src);
proc sql;
  create table old.grund&y as select b.PNR as dm_key
    , b.PNR as PNR
    , b.KOEN as KOEN
    , b.ALDER as ALDER
    , b.CIVST as CIVST
    , b.CIV_VFRA as CIV_VFRA
    , b.AEGTE_ID as AEGTE_ID
    , b.ANTBOERNF as ANTBOERNF
    , b.ANTBOERNH as ANTBOERNH
    , b.FOED_DAG as FOED_DAG
    , b.E_FAELLE_ID as EFALLE
    , u.HFAUDD as HFAUDD
    , case input(p.PSOC_STATUS_KODE, 8.) when 110 then 12 when 112 then 11 when 120 then 20 when 131 then 31 when 132 then 32 when 133 then 34 when 134 then 35 when 135 then 36 when 136 then 37 when 200 then 40 when 311 then 45 when 312 then 57 when 313 then 46 when 314 then 52 when 315 then 41 when 316 then 42 when 317 then 43 when 318 then 95 when 319 then 97 when 320 then 49 when 411 then 93 when 412 then 50 when 413 then 56 when 414 then 92 when 415 then 94 when 511 then 91 when 512 then 96 when 513 then 90 else . end as PSTILL
    , p.ERHVER as ERHVER
    , p.ERHVER79 as ERHVER79
    , p.ATPXX as ATPXX
    , i.BRUTTO as BRUTTO
    , i.AKTIEINDK as AKTIEINDK
    , i.KURSAKT as KURSAKT
    , i.PANTAKT as PANTAKT
    , i.OBLAKT as OBLAKT
    , i.BANKAKT as BANKAKT
    , i.BANKGAELD as BANKGAELD
    , i.OBLGAELD as OBLGAELD
    , i.PANTGAELD as PANTGAELD
    , i.KOEJD as KOEJD
    , i.PERINDKIALT as PERINDKIALT
    , i.ERHVERVSINDK_GL as ERHVERVSINDK_GL
    , i.OVERFORSINDK as OVERFORSINDK
    , i.FORMUEINDK_NY as FORMUEINDK_NY
    , i.QEFTLON as QEFTLON
    , i.LOENMV as LOENMV
  from raw.BEF&src.12 as b
    left join raw.UDDA&src.09 as u on b.PNR=u.PNR
    left join raw.IDAP&src. as p on b.PNR=p.PNR
    left join raw.IND&src.12 as i on b.PNR=i.PNR;
  alter table old.grund&y drop dm_key;
quit;
%mend;

%macro old_dode(y, src);
proc sql;
  create table old.dode2011 as select d.PNR as dm_key
    , d.PNR as PNR
    , d.DODDATO as DODDATO
    , d.DODDATO as DODSDATO
  from raw.DOD2025 as d
  where year(d.DODDATO) <= &y;
  alter table old.dode2011 drop dm_key;
quit;
%mend;

%macro old_lpr_pop(y, src);
proc sql;
  create table old.lpr_pop&y as select m.*
    , m.D_INDDTO as INDDTO
    , m.D_UDDTO as UDDTO
    , m.C_PATTYPE as PATTYPE
    , m.V_SENGDAGE as SENGDAGE
    , m.C_INDM as INDM
    , m.C_UDM as UDM
    , m.C_KONTAARS as KONTAARS
    , m.C_ADIAG as ADIAG
  from raw.LPR_ADM&src. as m;
quit;
%mend;

%macro old_lpradm(y, src);
proc sql;
  create table old.lpradm&y as select m.*
    , m.D_INDDTO as INDDTO
    , m.D_UDDTO as UDDTO
    , m.C_PATTYPE as PATTYPE
    , m.V_SENGDAGE as SENGDAGE
    , m.C_INDM as INDM
    , m.C_UDM as UDM
    , m.C_KONTAARS as KONTAARS
    , m.C_ADIAG as ADIAG
  from raw.LPR_ADM&src. as m;
quit;
%mend;

%macro old_lpr_indlaeggelser_(y, src);
proc sql;
  create table old.lpr_indlaeggelser_&y as select m.*
    , m.D_INDDTO as INDDTO
    , m.D_UDDTO as UDDTO
    , m.C_PATTYPE as PATTYPE
    , m.V_SENGDAGE as SENGDAGE
    , m.C_INDM as INDM
    , m.C_UDM as UDM
    , m.C_KONTAARS as KONTAARS
    , m.C_ADIAG as ADIAG
  from raw.LPR_ADM&src. as m;
quit;
%mend;

%macro old_lpr_diagnoser(y, src);
proc sql;
  create table old.lpr_diagnoser&y as select g.*
    , g.C_DIAG as DIAG
    , g.C_DIAGTYPE as DIAGTYPE
  from raw.LPR_DIAG&src. as g;
quit;
%mend;

%macro old_lprdiag(y, src);
proc sql;
  create table old.lprdiag&y as select g.*
    , g.C_DIAG as DIAG
    , g.C_DIAGTYPE as DIAGTYPE
  from raw.LPR_DIAG&src. as g;
quit;
%mend;

%macro old_lprdiagupd(y, src);
proc sql;
  create table old.lprdiagupd&y as select g.*
  from raw.LPR_DIAG&src. as g;
quit;
%mend;

%macro old_lprpop(y, src);
proc sql;
  create table old.lprpop&y as select m.*
    , m.D_INDDTO as INDDTO
    , m.D_UDDTO as UDDTO
    , m.C_PATTYPE as PATTYPE
    , m.V_SENGDAGE as SENGDAGE
    , m.C_INDM as INDM
    , m.C_UDM as UDM
    , m.C_KONTAARS as KONTAARS
    , m.C_ADIAG as ADIAG
  from raw.LPR_ADM&src. as m;
quit;
%mend;

%macro old_lpradmdiag(y, src);
proc sql;
  create table old.lpradmdiag&y as select g.*
    , m.PNR as PNR
    , m.C_PATTYPE as C_PATTYPE
    , m.D_INDDTO as D_INDDTO
    , m.D_UDDTO as D_UDDTO
    , m.C_ADIAG as C_ADIAG
  from raw.LPR_DIAG&src. as g
    left join raw.LPR_ADM&src. as m on g.RECNUM=m.RECNUM;
quit;
%mend;

%macro old_ftdb_father(y, src);
proc sql;
  create table old.ftdb_father as select t.PNR as dm_key
    , t.FAR1 as PNRF
    , t.MOR1 as PNRM
    , t.PNR as PNRB
    , t.KOEN as KOEN
    , t.FOED_DAG as FOED_DAG
  from raw.FTBARN&src. as t
  where t.FAR1 ne ' ';
  alter table old.ftdb_father drop dm_key;
quit;
%mend;

%macro old_ftdb_mother(y, src);
proc sql;
  create table old.ftdb_mother as select t.PNR as dm_key
    , t.FAR1 as PNRF
    , t.MOR1 as PNRM
    , t.PNR as PNRB
    , t.KOEN as KOEN
    , t.FOED_DAG as FOED_DAG
  from raw.FTBARN&src. as t
  where t.MOR1 ne ' ';
  alter table old.ftdb_mother drop dm_key;
quit;
%mend;

%macro old_mfrmorfar(y, src);
proc sql;
  create table old.mfrmorfar as select t.PNR as dm_key
    , t.PNR as PNR
    , t.FAR1 as PNRF
    , t.MOR1 as PNRM
  from raw.FTBARN&src. as t;
  alter table old.mfrmorfar drop dm_key;
quit;
%mend;

%macro old_bef(y, src);
proc sql;
  create table old.bef&y as select b.*
    , b.E_FAELLE_ID as EFALLE
    , b.MOR_ID as PNRM
    , b.FAR_ID as PNRF
    , b.FOED_DAG as FOEDDATO
    , b.AEGTE_ID as AEGTE_NR
    , b.MOR_ID as MOR_NR
    , b.FAR_ID as FAR_NR
  from raw.BEF&src.12 as b;
quit;
%mend;

%macro old_udda(y, src);
proc sql;
  create table old.udda&y as select u.*
    %if (&y >= 2008 and &y <= 2014) %then %do; , %if &dm_months=text %then %do; case when e0.PRIA_2015 is missing then ' ' else put(case when &y <= 2011 and e0.PRIA_2015 > 0 then e0.PRIA_2015-12 else e0.PRIA_2015 end, 3. -l) end as HFPRIA length=3 %end; %else %do; case when &y <= 2011 and e0.PRIA_2015 > 0 then e0.PRIA_2015-12 else e0.PRIA_2015 end as HFPRIA %end; %end;
    %if (&y >= 2009 and &y <= 2009) %then %do; , case when &y <= 2011 and e1.PRIA_2015 > 0 then e1.PRIA_2015-12 else e1.PRIA_2015 end as HFPRIA_N %end;
    %if (&y >= 2008 and &y <= 2014) %then %do; , %if &dm_months=text %then %do; case when e2.PRIA_2015 is missing then ' ' else put(case when &y <= 2011 and e2.PRIA_2015 > 0 then e2.PRIA_2015-12 else e2.PRIA_2015 end, 3. -l) end as ALMPRIA length=3 %end; %else %do; case when &y <= 2011 and e2.PRIA_2015 > 0 then e2.PRIA_2015-12 else e2.PRIA_2015 end as ALMPRIA %end; %end;
    %if (&y >= 2008 and &y <= 2014) %then %do; , %if &dm_months=text %then %do; case when e3.PRIA_2015 is missing then ' ' else put(case when &y <= 2011 and e3.PRIA_2015 > 0 then e3.PRIA_2015-12 else e3.PRIA_2015 end, 3. -l) end as EKPRIA length=3 %end; %else %do; case when &y <= 2011 and e3.PRIA_2015 > 0 then e3.PRIA_2015-12 else e3.PRIA_2015 end as EKPRIA %end; %end;
    , u.UDD as UDD_N
    %if (&y >= 2008 and &y <= 2014) %then %do; , e5.AFSP1E as HFFSP %end;
    %if (&y >= 2008 and &y <= 2015) %then %do; , e6.FSP1E as IGFSP %end;
    %if (&y >= 2008 and &y <= 2009) %then %do; , u.HFAUDD as HFUDD %end;
    %if (&y >= 2008 and &y <= 2009) %then %do; , u.ALMAUDD as ALMUDD %end;
    %if (&y >= 2008 and &y <= 2009) %then %do; , u.ERHAUDD as EKUDD %end;
    %if (&y >= 2008 and &y <= 2009) %then %do; , u.UDD as IGUDD %end;
  from raw.UDDA&src.09 as u
    left join work.dm_audd as e0 on u.HFAUDD=e0.AUDD
    left join work.dm_audd as e1 on u.HFAUDD=e1.AUDD
    left join work.dm_audd as e2 on u.ALMAUDD=e2.AUDD
    left join work.dm_audd as e3 on u.ERHAUDD=e3.AUDD
    left join work.dm_audd as e5 on u.HFAUDD=e5.AUDD
    left join work.dm_udd as e6 on u.UDD=e6.UDD;
quit;
%mend;

%macro old_idap(y, src);
proc sql;
  create table old.idap&y as select p.*
    %if (&y >= 2008 and &y <= 2022) %then %do; , p.ATPXX as ATP_AAR %end;
    %if (&y >= 2008 and &y <= 2022) %then %do; , p.ATPXX as ATPAAR %end;
    , p.ERHVER as ERHVERV_AKK
    , p.ERHVER79 as ERHVERV_1979
    , p.ATPXX as ATP_BELOEB_SATSB
    , p.PSOC_STATUS_KODE as JOB_P_SOCIO_KODE
  from raw.IDAP&src. as p;
quit;
%mend;

%macro old_idan(y, src);
proc sql;
  create table old.idan&y as select n0.*
    , n0.TYPE_2008 as TYPE
    , n0.ANSDAGE_2008 as ANSDAGE
    , n0.TYPE_2008 as JOB_TYPE
    , n0.CVRNR as JOB_CVRNR
    , n0.SMALT_LOEN_BELOEB as JOB_LOEN_BELOEB_SMAL
    , n0.SMAL_TIMELOEN as JOB_TIME_LOEN_SMAL
    , n0.BRED_TIMELOEN as JOB_TIME_LOEN_BRED
    , n0.ATP_BELOEB as JOB_ATP_BELOEB_SATSB
    %if (&y >= 2008 and &y <= 2023) %then %do; , s1.KOM as JOB_KOM_KODE %end;
    , n0.ARB_HOVED_BRA_DB07 as JOB_BRANCHE_DB07
    , n0.DISCO_KODE as JOB_DISCO_KODE
  from raw.IDAN&src. as n0
    %if &y <= 2023 %then %do; left join raw.IDAS&src. as s1 on n0.LBNR=s1.LBNR %end;;
quit;
%mend;

%macro old_idas(y, src);
proc sql;
  create table old.idas&y as select s0.*
    , s0.ARB_HOVED_BRA_DB07 as ARB_BRANCHE_DB07
    , s0.ARB_HOVED_BRA_DB07 as BRANCHE07
    , s0.KOM as ARB_KOM_KODE
    , s0.ANTNOV as ARB_ANSAT_ANTAL_NOV
  from raw.IDAS&src. as s0;
quit;
%mend;

%macro old_ind(y, src);
proc sql;
  create table old.ind&y as select i.*
    , i.EJENDOMSVURDERING as KOEJD_NY05
  from raw.IND&src.12 as i;
quit;
%mend;

%macro old_ras(y, src);
proc sql;
  create table old.ras&y as select r0.*
    , r0.HELTID_32_KODE as HELTID_DELTID_32_KODE
    , r0.SOC_STATUS_KODE as JOB_SOCIO_KODE
  from raw.RAS&src.11 as r0;
quit;
%mend;

%macro old_bfl(y, src);
proc sql;
  create table old.bfl&y as select q0.*
    , q0.AJO_JOB_START_DATO as START_DATO
    , q0.AJO_JOB_SLUT_DATO as SLUT_DATO
    , q0.AJO_CVR_NR_FRA_PROD_JOB as JOB_CVRNR
    , q0.AJO_ARB_KOMKODE as JOB_KOM_KODE
    , q0.AJO_BRANCHE07 as JOB_BRANCHE_DB07
    , q0.AJO_SMALT_LOENBELOEB as JOB_LOEN_BELOEB_SMAL
    , q0.AJO_BREDT_LOENBELOEB as JOB_LOEN_BELOEB_BRED
    , q0.AJO_LOENTIMER as JOB_LOEN_TIMER
    , q0.AJO_INDBERETTEDE_LOENTIMER as JOB_INDBERETTEDE_LOENTIMER
    , q0.AJO_FULDTID_BESKAEFTIGET as JOB_FULDTID_BESKAEFTIGET
    , q0.VMO_DISCO_KODE as JOB_DISCO_KODE
  from raw.BFL&src.12 as q0;
quit;
%mend;

%macro old_real(y, src);
proc sql;
  create table old.real&y as select a0.*
    %if (&y >= 2019 and &y <= 2021) %then %do; , a0.LAANNR as LAANNR2018 %end;
  from raw.REAL&src. as a0;
quit;
%mend;

%macro old_pensform(y, src);
proc sql;
  create table old.pensform&y as select z0.*
    , z0.PF_KTRAKNR_DST as KONTRAKTNR
  from raw.PENSFORM&src. as z0;
quit;
%mend;

%macro old_firm(y, src);
proc sql;
  create table old.firm&y as select w0.*
    , w0.GF_OMS as OMS_FIRM
    , w0.GF_AT as AT_FIRM
    , w0.GF_EGUL as EGUL_FIRM
    , w0.GF_AINV as AINV_FIRM
    , w0.GF_RFEP as RFEP_FIRM
    , w0.GF_ANSATTE as CVR_ANSAT_NOV_ANTAL
    , w0.GF_BRANCHE as CVR_BRANCHE_DB07
  from raw.FIRM&src. as w0;
quit;
%mend;

%macro old_fire(y, src);
proc sql;
  create table old.fire&y as select v0.*
    %if (&y >= 2009 and &y <= 2021) %then %do; , v0.HOVED_CVR_NR as CVRNR %end;
  from raw.FIRE&src. as v0;
quit;
%mend;

%macro old_akm(y, src);
proc sql;
  create table old.akm&y as select k0.*
    %if (&y >= 2010 and &y <= 2013) %then %do; , k0.DISCO08_ALLE_INDK_13 as DISCO08_ALLE_INDK %end;
  from raw.AKM&src.12 as k0;
quit;
%mend;

%macro old_lpr_diag(y, src);
proc sql;
  create table old.lpr_diag&y as select g.*
    , g.C_DIAG as DIAG
    , g.C_DIAGTYPE as DIAGTYPE
  from raw.LPR_DIAG&src. as g;
quit;
%mend;

%macro old_ejvk(y, src);
proc sql;
  create table old.ejvk&y as select e1.*
    , e1.EJENDOMSNUMMER as EJDNR
    , e1.KOM as KOMNR
  from raw.EJVK&src. as e1;
quit;
%mend;

%macro old_ejer(y, src);
proc sql;
  create table old.ejer&y as select e0.*
    , e0.EJENDOMSNUMMER as EJDNR
    , e0.KOM as KOMNR
  from raw.EJER&src. as e0;
quit;
%mend;

%macro old_formejer(y, src);
proc sql;
  create table old.formejer&y as select e2.*
    , e2.EJENDOMSNUMMER as EJDNR
  from raw.FORMEJER&src. as e2;
quit;
%mend;

%macro old_ejsa(y, src);
proc sql;
  create table old.ejsa&y as select e3.*
    , e3.EJENDOMSNUMMER as EJDNR
    , e3.KOM_KD as KOM
    , e3.KONT_OMREGN_DATO as KDATO
    , e3.SKOEDE_DATO as SKDATO
  from raw.EJSA&src. as e3;
quit;
%mend;

%macro old_bol(y, src);
proc sql;
  create table old.bol&y as select o0.*
    , o0.EJENDOMSNUMMER as EJDNR
    , o0.EJERLEJLIGHEDSNUMMER as EJERLEJNR
    , o0.BOLIGTYPE as BOLIGTYP
  from raw.BOL&src.12 as o0;
quit;
%mend;

%macro old_ftdb(y, src);
proc sql;
  create table old.ftdb&y as select t0.*
    , t0.PNRB as PNR
  from raw.FTDB&src. as t0;
quit;
%mend;

%macro old_fida(y, src);
proc sql;
  create table old.fida&y as select y0.*
    , y0.CVRNR as JURNR
  from raw.FIDA&src. as y0;
quit;
%mend;

%macro old_ofre(y, src);
proc sql;
  create table old.ofre&y as select x0.*
  from raw.KROF&src.12 as x0;
quit;
%mend;

%macro old_kvindeboern(y, src);
proc sql;
  create table old.kvindeboern&y as select t0.PNRB as dm_key
    , t0.PNRM as PNR
    , t0.FODTDATO as FODTDATO
    , t0.KQN as KQN
    , t0.MDOED as MDOED
  from raw.FTDB&src. as t0;
  alter table old.kvindeboern&y drop dm_key;
quit;
%mend;

%macro old_fertilitet(y, src);
proc sql;
  create table old.fertilitet&y as select t0.PNRB as dm_key
    , t0.PNRB as PNRB
    , t0.PNRM as PNRM
    , t0.PNRF as PNRF
    , t0.FODTDATO as FODTDATO
    , t0.KQN as KQN
    , t0.MDOED as MDOED
  from raw.FTDB&src. as t0;
  alter table old.fertilitet&y drop dm_key;
quit;
%mend;

%macro old_psykadm(y, src);
proc sql;
  create table old.psykadm&y as select h0.*
  from raw.PSYK_ADM&src. as h0;
quit;
%mend;

%macro old_lpsyadm(y, src);
proc sql;
  create table old.lpsyadm&y as select h0.*
  from raw.PSYK_ADM&src. as h0;
quit;
%mend;

%macro old_vars(y, src);
proc sql;
  create table old.vars&y as select g0.*
    , put(&y, 4.) as AAR length=4
    , g0.VARENR as VARE_NR
    , g0.FAG_NR as RAPPORT_ID
    , g0.CVRNR as JURNR
  from raw.VARS&src. as g0;
quit;
%mend;

%macro old_fui(y, src);
proc sql;
  create table old.fui&y as select r1.*
    %if (&y >= 2009 and &y <= 2024) %then %do; , (%if &y >= 2009 and &y <= 2014 %then %do; case when r1.K_DK_ER_KONC > 0 then r1.K_DK_ER_KONC else 0 end + case when r1.K_DK_ER_ANDRE > 0 then r1.K_DK_ER_ANDRE else 0 end + case when r1.K_DK_HL > 0 then r1.K_DK_HL else 0 end + case when r1.K_DK_GTS > 0 then r1.K_DK_GTS else 0 end + case when r1.K_DK_OFF_FORSKINST > 0 then r1.K_DK_OFF_FORSKINST else 0 end + case when r1.K_DK_ANDRE > 0 then r1.K_DK_ANDRE else 0 end + case when r1.K_U_ER_KONC > 0 then r1.K_U_ER_KONC else 0 end + case when r1.K_U_ER_ANDRE > 0 then r1.K_U_ER_ANDRE else 0 end + case when r1.K_U_OFF > 0 then r1.K_U_OFF else 0 end + case when r1.K_DK_KONS_VIRK > 0 then r1.K_DK_KONS_VIRK else 0 end + case when r1.K_U_ER_KONS_VIRK > 0 then r1.K_U_ER_KONS_VIRK else 0 end %end; %if &y >= 2015 and &y <= 2018 %then %do; case when r1.K_DK_GTS > 0 then r1.K_DK_GTS else 0 end + case when r1.K_EGEN_KONC > 0 then r1.K_EGEN_KONC else 0 end + case when r1.K_HL > 0 then r1.K_HL else 0 end + case when r1.K_ANDRE_ER_KONS > 0 then r1.K_ANDRE_ER_KONS else 0 end + case when r1.K_ANDRE > 0 then r1.K_ANDRE else 0 end %end; %if &y >= 2019 and &y <= 2099 %then %do; case when r1.K_DK_ER_KONC > 0 then r1.K_DK_ER_KONC else 0 end + case when r1.K_DK_ER_ANDRE > 0 then r1.K_DK_ER_ANDRE else 0 end + case when r1.K_DK_HL > 0 then r1.K_DK_HL else 0 end + case when r1.K_DK_GTS > 0 then r1.K_DK_GTS else 0 end + case when r1.K_DK_OFF_FORSKINST > 0 then r1.K_DK_OFF_FORSKINST else 0 end + case when r1.K_DK_ANDRE > 0 then r1.K_DK_ANDRE else 0 end + case when r1.K_U_ER_KONC > 0 then r1.K_U_ER_KONC else 0 end + case when r1.K_U_ER_ANDRE > 0 then r1.K_U_ER_ANDRE else 0 end + case when r1.K_U_OFF > 0 then r1.K_U_OFF else 0 end + case when r1.K_DK_KONS_VIRK > 0 then r1.K_DK_KONS_VIRK else 0 end + case when r1.K_U_ER_KONS_VIRK > 0 then r1.K_U_ER_KONS_VIRK else 0 end %end;) as K_TOTAL %end;
    %if (&y >= 2008 and &y <= 2008) %then %do; , (case when r1.U_LON > 0 then r1.U_LON else 0 end + case when r1.U_OEVDRIFT > 0 then r1.U_OEVDRIFT else 0 end + case when r1.U_ANLAEG > 0 then r1.U_ANLAEG else 0 end + case when r1.U_APP > 0 then r1.U_APP else 0 end) as U_TOTAL %end;
  from %if &y <= 2008 %then raw.FUI&src.; %else raw.FUI_FORSK&src.; as r1;
quit;
%mend;

%macro old_urte(y, src);
proc sql;
  create table old.urte&y as select l0.*
    , &y as YEAR
    %if (&y >= 2020 and &y <= 2025) %then %do; , &y as INDK_AAR %end;
    , l0.KTO_NR as KTO_FINAL
    , l0.EJERSTATUS_KOD as EJERSTATU_KOD
  from raw.RAW_URTE_PERS&src.12 as l0;
quit;
%mend;

%macro old_urtepers(y, src);
proc sql;
  create table old.urtepers&y as select l0.*
    , &y as YEAR
    %if (&y >= 2020 and &y <= 2025) %then %do; , &y as INDK_AAR %end;
    , l0.KTO_NR as KTO_FINAL
    , l0.EJERSTATUS_KOD as EJERSTATU_KOD
  from raw.RAW_URTE_PERS&src.12 as l0;
quit;
%mend;

%macro old_irte(y, src);
proc sql;
  create table old.irte&y as select d0.*
    , &y as YEAR
    %if (&y >= 2020 and &y <= 2025) %then %do; , &y as INDK_AAR %end;
    , d0.KTO_NR as KTO_FINAL
  from raw.RAW_IRTE_PERS&src.12 as d0;
quit;
%mend;

%macro old_irtepers(y, src);
proc sql;
  create table old.irtepers&y as select d0.*
    , &y as YEAR
    %if (&y >= 2020 and &y <= 2025) %then %do; , &y as INDK_AAR %end;
    , d0.KTO_NR as KTO_FINAL
  from raw.RAW_IRTE_PERS&src.12 as d0;
quit;
%mend;

%macro old_idapall5(y, src);
%dm_mainjob(&src);
proc sql;
  create table old.idapall5&y as select p.PNR as dm_key
    , p.PNR as PNR
    , put(&y, 4.) as AAR length=4
    , b.KOEN as KOEN
    , b.ALDER as ALDER
    , b.FOED_DAG as FOED_DAG
    , b.KOM as KOM
    , b.IE_TYPE as IE_TYPE
    , b.OPR_LAND as OPR_LAND
    , b.AEGTE_ID as AEGTE_NR
    , u.HFAUDD as HFAUDD
    , u.HF_VFRA as HF_VFRA
    , u.UDD as UDD
    , u.IG_VFRA as IG_VFRA
    , u.IGINSTNR as IGINSTNR
    , u.ALMAUDD as ALMAUDD
    , u.ERHAUDD as ERHAUDD
    , %if &dm_months=text %then %do; case when e16.PRIA_2015 is missing then ' ' else put(case when &y <= 2011 and e16.PRIA_2015 > 0 then e16.PRIA_2015-12 else e16.PRIA_2015 end, 3. -l) end as HFPRIA length=3 %end; %else %do; case when &y <= 2011 and e16.PRIA_2015 > 0 then e16.PRIA_2015-12 else e16.PRIA_2015 end as HFPRIA %end;
    , n.TYPE_2008 as TYPE
    , n.SMALT_LOEN_BELOEB as JOBLON
    , n.SMAL_TIMELOEN as TIMELON
    , n.ATP_BELOEB as JOBATP
    , ' ' as ARBGNR length=8
    , n.CVRNR as CVRNR
    , n.LBNR as LBNR
    , s.KOM as AKOM
    , p.ERHVER as ERHVER
    , p.ERHVER79 as ERHVER79
    , p.ATPXX as ATPXX
    , p.ARLEDGR_NETTO as ARLEDGR
    , p.SAMLET_SMALT_LOEN_BELOEB as LONIND
    , case input(p.PSOC_STATUS_KODE, 8.) when 110 then 12 when 112 then 11 when 120 then 20 when 131 then 31 when 132 then 32 when 133 then 34 when 134 then 35 when 135 then 36 when 136 then 37 when 200 then 40 when 311 then 45 when 312 then 57 when 313 then 46 when 314 then 52 when 315 then 41 when 316 then 42 when 317 then 43 when 318 then 95 when 319 then 97 when 320 then 49 when 411 then 93 when 412 then 50 when 413 then 56 when 414 then 92 when 415 then 94 when 511 then 91 when 512 then 96 when 513 then 90 else . end as PSTILL
    %if (&y >= 2008 and &y <= 2009) %then %do; , ' ' as DISCO08_ALLE_INDK length=8 %end;
    %if (&y >= 2010 and &y <= 2013) %then %do; , k.DISCO08_ALLE_INDK_13 as DISCO08_ALLE_INDK %end;
    %if (&y >= 2010 and &y <= 2013) %then %do; , ' ' as DISCOALLE_INDK length=8 %end;
    , i.LOENMV as LOENMV
    , i.ERHVERVSINDK_GL as ERHVERVSINDK_GL
  from raw.IDAP&src. as p
    left join raw.BEF&src.12 as b on p.PNR=b.PNR
    left join raw.UDDA&src.09 as u on p.PNR=u.PNR
    left join work.dm_job as n on p.PNR=n.PNR
    left join raw.AKM&src.12 as k on p.PNR=k.PNR
    left join raw.IND&src.12 as i on p.PNR=i.PNR
    left join raw.IDAS&src. as s on n.LBNR=s.LBNR
    left join work.dm_audd as e16 on u.HFAUDD=e16.AUDD;
  alter table old.idapall5&y drop dm_key;
quit;
%mend;

%macro old_uddaupd(y, src);
proc sql;
  create table old.uddaupd&y as select u.*
    %if (&y >= 2008 and &y <= 2014) %then %do; , %if &dm_months=text %then %do; case when e0.PRIA_2015 is missing then ' ' else put(case when &y <= 2011 and e0.PRIA_2015 > 0 then e0.PRIA_2015-12 else e0.PRIA_2015 end, 3. -l) end as HFPRIA length=3 %end; %else %do; case when &y <= 2011 and e0.PRIA_2015 > 0 then e0.PRIA_2015-12 else e0.PRIA_2015 end as HFPRIA %end; %end;
    %if (&y >= 2009 and &y <= 2009) %then %do; , case when &y <= 2011 and e1.PRIA_2015 > 0 then e1.PRIA_2015-12 else e1.PRIA_2015 end as HFPRIA_N %end;
    %if (&y >= 2008 and &y <= 2014) %then %do; , %if &dm_months=text %then %do; case when e2.PRIA_2015 is missing then ' ' else put(case when &y <= 2011 and e2.PRIA_2015 > 0 then e2.PRIA_2015-12 else e2.PRIA_2015 end, 3. -l) end as ALMPRIA length=3 %end; %else %do; case when &y <= 2011 and e2.PRIA_2015 > 0 then e2.PRIA_2015-12 else e2.PRIA_2015 end as ALMPRIA %end; %end;
    %if (&y >= 2008 and &y <= 2014) %then %do; , %if &dm_months=text %then %do; case when e3.PRIA_2015 is missing then ' ' else put(case when &y <= 2011 and e3.PRIA_2015 > 0 then e3.PRIA_2015-12 else e3.PRIA_2015 end, 3. -l) end as EKPRIA length=3 %end; %else %do; case when &y <= 2011 and e3.PRIA_2015 > 0 then e3.PRIA_2015-12 else e3.PRIA_2015 end as EKPRIA %end; %end;
    , u.UDD as UDD_N
    %if (&y >= 2008 and &y <= 2014) %then %do; , e5.AFSP1E as HFFSP %end;
    %if (&y >= 2008 and &y <= 2015) %then %do; , e6.FSP1E as IGFSP %end;
    %if (&y >= 2008 and &y <= 2009) %then %do; , u.HFAUDD as HFUDD %end;
    %if (&y >= 2008 and &y <= 2009) %then %do; , u.ALMAUDD as ALMUDD %end;
    %if (&y >= 2008 and &y <= 2009) %then %do; , u.ERHAUDD as EKUDD %end;
    %if (&y >= 2008 and &y <= 2009) %then %do; , u.UDD as IGUDD %end;
  from raw.UDDA&src.09 as u
    left join work.dm_audd as e0 on u.HFAUDD=e0.AUDD
    left join work.dm_audd as e1 on u.HFAUDD=e1.AUDD
    left join work.dm_audd as e2 on u.ALMAUDD=e2.AUDD
    left join work.dm_audd as e3 on u.ERHAUDD=e3.AUDD
    left join work.dm_audd as e5 on u.HFAUDD=e5.AUDD
    left join work.dm_udd as e6 on u.UDD=e6.UDD;
quit;
%mend;

%macro old_indupd(y, src);
proc sql;
  create table old.indupd&y as select i.*
    , i.EJENDOMSVURDERING as KOEJD_NY05
  from raw.IND&src.12 as i;
quit;
%mend;

%macro old_empty(table, columns);      /* adds columns, empty, unless the table has them */
%local k c id new;
%let id=%sysfunc(open(&table)); %let new=;
%do k=1 %to %sysfunc(countw(&columns, %str( )));
  %let c=%scan(&columns, &k, %str( ));
  %if %sysfunc(varnum(&id, &c))=0 %then %let new=&new &c; %else %put NOTE: &table: &c is in the table, so it is not emptied.;
%end;
%let id=%sysfunc(close(&id));
%if %length(&new) %then %do; data &table; set &table; length &new $ 1; run; %end;
%mend;

%macro old_today(file, y);      /* a file of today that has no older names, copied as it is */
%local ds;
proc sql noprint;
  select strip(memname) into :ds trimmed from dictionary.tables where libname='RAW' and memtype='DATA' and prxmatch("/^%upcase(&file)&y(\d\d)?\s*$/", memname);
quit;
data old.&file&y; set raw.&ds; run;
%mend;

%macro old_file(file, first, last, jan, view=, empty=);
%local y stem name aar drop nv cv known updated one;
%if %length(&jan)=0 %then %let jan=%eval(%sysfunc(findw(fam efamdata, %lowcase(&file)))>0);   /* 1: the year of 1 January, the default for fam and efamdata */
%if &jan and %sysfunc(findw(fam efamdata personer familie bef, %lowcase(&file)))=0 %then %do; %put WARNING: &file: only fam efamdata personer familie bef can have the year of 1 January, so the years asked for are made from the files of the same years.; %let jan=0; %end;
%let file=%lowcase(&file); %let one=0; %let updated=&view; %let name=&file.v; %let stem=&file; %let known=0; %let aar=0; %let drop=; %let nv=; %let cv=;
%if &file=%str(indh) %then %do; %let known=1; %let name=indhv; %let aar=0; %if &first <= 2009 and &last >= 2008 %then %let drop=&drop DISCOALLE_INDK; %if &first <= 2009 and &last >= 2008 %then %let drop=&drop DISCOK; %if &first <= 2013 and &last >= 2010 %then %let cv=&cv DISCOALLE_INDK; %if not (&first <= 2013 and &last >= 2010) and ((&first <= 2009 and &last >= 2008)) %then %let cv=&cv DISCO08_ALLE_INDK; %end;
%if &file=%str(indk) %then %do; %let known=1; %let name=indkv; %let aar=0; %if &first <= 2009 and &last >= 2008 %then %let drop=&drop DISCOALLE_INDK; %if &first <= 2009 and &last >= 2008 %then %let drop=&drop DISCOK; %if &first <= 2013 and &last >= 2010 %then %let cv=&cv DISCOALLE_INDK; %if not (&first <= 2013 and &last >= 2010) and ((&first <= 2009 and &last >= 2008)) %then %let cv=&cv DISCO08_ALLE_INDK; %end;
%if &file=%str(formue) %then %do; %let known=1; %let name=formue; %let aar=0; %end;
%if &file=%str(personer) %then %do; %let known=1; %let name=personer; %let aar=1; %end;
%if &file=%str(familie) %then %do; %let known=1; %let name=familie; %let aar=1; %end;
%if &file=%str(fam) %then %do; %let known=1; %let name=famv; %let aar=0; %if not (&first <= 2015 and &last >= 2008) and not (&first <= 2018 and &last >= 2018) and ((&first <= 2017 and &last >= 2016)) %then %let nv=&nv ALDAELDST; %if not (&first <= 2015 and &last >= 2008) and not (&first <= 2018 and &last >= 2018) and ((&first <= 2017 and &last >= 2016)) %then %let nv=&nv ALDYNGST; %if not (&first <= 2017 and &last >= 2016) and ((&first <= 2015 and &last >= 2008) or (&first <= 2018 and &last >= 2018)) %then %let nv=&nv ALDALDBF; %if not (&first <= 2017 and &last >= 2016) and ((&first <= 2015 and &last >= 2008) or (&first <= 2018 and &last >= 2018)) %then %let nv=&nv ALDYNGBF; %end;
%if &file=%str(efamdata) %then %do; %let known=1; %let name=efamdata; %let aar=0; %end;
%if &file=%str(persondata) %then %do; %let known=1; %let name=persondata; %let aar=0; %end;
%if &file=%str(idapall) %then %do; %let known=1; %let name=idapall; %let aar=1; %if &first <= 2009 and &last >= 2008 %then %let drop=&drop DISCOALLE_INDK; %end;
%if &file=%str(uddany) %then %do; %let known=1; %let name=uddanyv; %let aar=0; %if &first <= 2016 and &last >= 2016 %then %let drop=&drop IGFSP; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2016 and &last >= 2015)) and &dm_months=number %then %let nv=&nv HFPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2016 and &last >= 2015)) and &dm_months=text %then %let cv=&cv HFPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2016 and &last >= 2015)) %then %let nv=&nv HFFSP; %end;
%if &file=%str(_udd) %then %do; %let known=1; %let name=_udd; %let aar=1; %end;
%if &file=%str(grund) %then %do; %let known=1; %let name=grund; %let aar=0; %end;
%if &file=%str(dode) %then %do; %let known=1; %let name=dode2011; %let aar=0; %let one=2011; %end;
%if &file=%str(lpr_pop) %then %do; %let known=1; %let name=lpr_popv; %let aar=0; %end;
%if &file=%str(lpradm) %then %do; %let known=1; %let name=lpradmv; %let aar=0; %end;
%if &file=%str(lpr_indlaeggelser_) %then %do; %let known=1; %let name=lpr_indlaeggelser_; %let aar=0; %end;
%if &file=%str(lpr_diagnoser) %then %do; %let known=1; %let name=lpr_diagnoser; %let aar=0; %end;
%if &file=%str(lprdiag) %then %do; %let known=1; %let name=lprdiagv; %let aar=0; %end;
%if &file=%str(lprdiagupd) %then %do; %let known=1; %let name=lprdiagupdv; %let aar=0; %if &first <= 2018 and &last >= 2008 %then %let cv=&cv C_DIAGMOD; %end;
%if &file=%str(lprpop) %then %do; %let known=1; %let name=lprpopv; %let aar=0; %end;
%if &file=%str(lpradmdiag) %then %do; %let known=1; %let name=lpradmdiag; %let aar=0; %end;
%if &file=%str(ftdb_father) %then %do; %let known=1; %let name=ftdb_father; %let aar=0; %let one=2025; %end;
%if &file=%str(ftdb_mother) %then %do; %let known=1; %let name=ftdb_mother; %let aar=0; %let one=2025; %end;
%if &file=%str(mfrmorfar) %then %do; %let known=1; %let name=mfrmorfar; %let aar=0; %let one=2025; %end;
%if &file=%str(bef) %then %do; %let known=1; %let name=befv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2025 and &last >= 2007 %then %let nv=&nv VAN_VTIL; %end;
%if &file=%str(udda) %then %do; %let known=1; %let name=uddav; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2025 and &last >= 2016 %then %let drop=&drop IGFSP; %if &first <= 2025 and &last >= 2010 %then %let drop=&drop HFUDD; %if &first <= 2025 and &last >= 2010 %then %let drop=&drop ALMUDD; %if &first <= 2025 and &last >= 2010 %then %let drop=&drop EKUDD; %if &first <= 2025 and &last >= 2010 %then %let drop=&drop IGUDD; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=number %then %let nv=&nv HFPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=text %then %let cv=&cv HFPRIA; %if not (&first <= 2009 and &last >= 2009) and ((&first <= 2008 and &last >= 2008) or (&first <= 2025 and &last >= 2010)) %then %let nv=&nv HFPRIA_N; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=number %then %let nv=&nv ALMPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=text %then %let cv=&cv ALMPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=number %then %let nv=&nv EKPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=text %then %let cv=&cv EKPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) %then %let nv=&nv HFFSP; %end;
%if &file=%str(idap) %then %do; %let known=1; %let name=idapv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2024 and &last >= 2023 %then %let drop=&drop ATP_AAR; %if &first <= 2024 and &last >= 2023 %then %let drop=&drop ATPAAR; %if &first <= 2024 and &last >= 2008 %then %let nv=&nv ARLEDGR LONIND SLON; %if &first <= 2024 and &last >= 2008 %then %let cv=&cv PSTILL SSTILL; %end;
%if &file=%str(idan) %then %do; %let known=1; %let name=idanv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2024 and &last >= 2024 %then %let drop=&drop JOB_KOM_KODE; %if &first <= 2024 and &last >= 2008 %then %let nv=&nv JOBLON TIMELON JOBATP ARBLED; %if &first <= 2024 and &last >= 2008 %then %let cv=&cv PERSBRC PERSBRC07 TILKNYT JOBKAT STILL TLONKVAL ARBSTK ARBGNR; %end;
%if &file=%str(idas) %then %do; %let known=1; %let name=idasv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2023 and &last >= 2008 %then %let cv=&cv BRANCHE1 BRANCHE03; %end;
%if &file=%str(ind) %then %do; %let known=1; %let name=indv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2025 and &last >= 2008 %then %let nv=&nv QAKTIVF QPASSIV FORM OVERG AMTSSK DELPENS KONT_GL OVSKEJD ST6PCT ST12PCT ST22PCT; %end;
%if &file=%str(ras) %then %do; %let known=1; %let name=rasv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2024 and &last >= 2008 %then %let nv=&nv SOCSTIL_KODE NOVPRIO BRANCHE_KODE LOENBLB ANSFRA ANSTIL ARBSTIL NYARB; %if &first <= 2024 and &last >= 2008 %then %let cv=&cv HELTID_DELTID_KODE ARBGNR DISCO_RAS_KODE FUNKTION_KODE AKASSE_RAS FORSKAT_RAS DSKOD ARBRANCE; %end;
%if &file=%str(bfl) %then %do; %let known=1; %let name=bflv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(real) %then %do; %let known=1; %let name=realv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2018 and &last >= 2012 %then %let drop=&drop LAANNR2018; %if &first <= 2025 and &last >= 2022 %then %let drop=&drop LAANNR2018; %end;
%if &file=%str(pensform) %then %do; %let known=1; %let name=pensformv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(firm) %then %do; %let known=1; %let name=firmv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2022 and &last >= 2008 %then %let nv=&nv START_DATO OPHOER_DATO; %if &first <= 2022 and &last >= 2008 %then %let cv=&cv GF_BRANCHE_93; %end;
%if &file=%str(fire) %then %do; %let known=1; %let name=firev; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(akm) %then %do; %let known=1; %let name=akmv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2025 and &last >= 2014 %then %let drop=&drop DISCO08_ALLE_INDK; %if &first <= 2009 and &last >= 2008 %then %let drop=&drop DISCOALLE_INDK; %if &first <= 2009 and &last >= 2008 %then %let drop=&drop DISCO_ALLE_INDK_13; %if &first <= 2025 and &last >= 2010 %then %let cv=&cv DISCOALLE_INDK DISCO_ALLE_INDK_13; %if &first <= 2025 and &last >= 2008 %then %let nv=&nv SOCIO SOCIO_GL NYSTGR BRANCHE_77; %if not (&first <= 2013 and &last >= 2010) and ((&first <= 2009 and &last >= 2008)) %then %let cv=&cv DISCO08_ALLE_INDK; %end;
%if &file=%str(lpr_diag) %then %do; %let known=1; %let name=lpr_diagv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %if &first <= 2018 and &last >= 2008 %then %let cv=&cv C_DIAGMOD; %end;
%if &file=%str(ejvk) %then %do; %let known=1; %let name=ejvkv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(ejer) %then %do; %let known=1; %let name=ejerv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(formejer) %then %do; %let known=1; %let name=formejerv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(ejsa) %then %do; %let known=1; %let name=ejsav; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(bol) %then %do; %let known=1; %let name=bolv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(ftdb) %then %do; %let known=1; %let name=ftdbv; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(fida) %then %do; %let known=1; %let name=fidav; %let aar=0; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(ofre) %then %do; %let known=1; %let name=ofre; %let aar=0; %end;
%if &file=%str(kvindeboern) %then %do; %let known=1; %let name=kvindeboern; %let aar=0; %end;
%if &file=%str(fertilitet) %then %do; %let known=1; %let name=fertilitet; %let aar=0; %end;
%if &file=%str(psykadm) %then %do; %let known=1; %let name=psykadm; %let aar=0; %end;
%if &file=%str(lpsyadm) %then %do; %let known=1; %let name=lpsyadm; %let aar=0; %end;
%if &file=%str(vars) %then %do; %let known=1; %let name=varsv; %let aar=1; %let stem=&file&updated; %let name=&stem.v; %end;
%if &file=%str(fui) %then %do; %let known=1; %let name=fui; %let aar=0; %if &first <= 2024 and &last >= 2008 %then %let nv=&nv K_U_FORSKINST; %end;
%if &file=%str(urte) %then %do; %let known=1; %let name=urtev; %let aar=0; %end;
%if &file=%str(urtepers) %then %do; %let known=1; %let name=urtepersv; %let aar=0; %end;
%if &file=%str(irte) %then %do; %let known=1; %let name=irtev; %let aar=0; %end;
%if &file=%str(irtepers) %then %do; %let known=1; %let name=irtepersv; %let aar=0; %end;
%if &file=%str(idapall5) %then %do; %let known=1; %let name=idapall5; %let aar=1; %if &first <= 2009 and &last >= 2008 %then %let drop=&drop DISCOALLE_INDK; %end;
%if &file=%str(uddaupd) %then %do; %let known=1; %let name=uddaupdv; %let aar=0; %if &first <= 2025 and &last >= 2016 %then %let drop=&drop IGFSP; %if &first <= 2025 and &last >= 2010 %then %let drop=&drop HFUDD; %if &first <= 2025 and &last >= 2010 %then %let drop=&drop ALMUDD; %if &first <= 2025 and &last >= 2010 %then %let drop=&drop EKUDD; %if &first <= 2025 and &last >= 2010 %then %let drop=&drop IGUDD; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=number %then %let nv=&nv HFPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=text %then %let cv=&cv HFPRIA; %if not (&first <= 2009 and &last >= 2009) and ((&first <= 2008 and &last >= 2008) or (&first <= 2025 and &last >= 2010)) %then %let nv=&nv HFPRIA_N; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=number %then %let nv=&nv ALMPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=text %then %let cv=&cv ALMPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=number %then %let nv=&nv EKPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) and &dm_months=text %then %let cv=&cv EKPRIA; %if not (&first <= 2014 and &last >= 2008) and ((&first <= 2025 and &last >= 2015)) %then %let nv=&nv HFFSP; %end;
%if &file=%str(indupd) %then %do; %let known=1; %let name=indupdv; %let aar=0; %if &first <= 2025 and &last >= 2008 %then %let nv=&nv QAKTIVF QPASSIV FORM OVERG AMTSSK DELPENS KONT_GL OVSKEJD ST6PCT ST12PCT ST22PCT; %end;
%if &known=0 and %length(&empty)=0 %then %do; %put ERROR: &file is not a file of this program.; %return; %end;
%if %sysfunc(findw(idapall idan idapall5, %lowcase(&file))) %then %put NOTE: &file: the older type had a value 3, the most important job outside November. It is gone from 2008: such jobs are E, and code that looks for 3 finds nobody.;
%if &one=0 and &first > &last %then %do; %put ERROR: &file: the first year is after the last, so nothing is made.; %return; %end;
%if &one %then %do; %put NOTE: &file is one file for all years, and the years asked for are not used.; %old_&file(&one, &one); %if %length(&empty) %then %old_empty(old.&name, &empty); %end;
%else %do;
  %do y=&first %to &last;
    %if &known %then %old_&file(&y, %eval(&y-&jan)); %else %old_today(&file, &y);
    %if %length(&empty) %then %old_empty(old.&file&y, &empty);
  %end;
  data old.&name;
    %if &file=fam %then %do; length KOM $ 3; %end;      /* a number in the file of 2016, text in the others */
    set %do y=&first %to &last; old.&file&y %if &file=fam and &y=2016 %then (rename=(KOM=dm_kom)); %end; %if &aar=0 %then indsname=dm_from;;
    %if &file=fam and &first <= 2016 and &last >= 2016 %then %do; if dm_kom ne . then KOM = put(dm_kom, 3.); drop dm_kom; %end;
    %if &aar=0 %then %do; &stem.sourceyear = input(substr(dm_from, length(dm_from)-3), 4.); %end;
    %if %length(&nv) %then %do; length &nv 8; %end; %if %length(&cv) %then %do; length &cv $ 8; %end;      /* columns the real file has in earlier years only: empty */
    %if %length(&drop) %then %do; drop &drop; %put NOTE: &file: left out of the stack, because Datamark cannot fill every year: &drop; %end;
  run;
%end;
%mend;
