/* datamark_import.sas: the CSV files of Datamark as SAS datasets, one library, and stacked views. Made by make_sas_import.py.
   NOT RUN IN SAS. Its names, order, types and lengths were compared with every CSV file by a program (check_sas_import.py);
   that SAS accepts it, the macros and the views are not verified. Base SAS only (no SAS/ACCESS).
   Fill in the two folders, submit the file. Files that are not in the folder are skipped with a note.
   BEF.KOM, BEF.REG and IDAP.PSOC_STATUS_KODE are text here, as Statistics Denmark says; in Datamark's Stata files they are numbers.
   Source of the labels: Statistics Denmark. */
%let dm_csv = C:\datamark\csv;      /* folder with BEF200812.csv ... */
%let dm_lib = C:\datamark\sas;      /* an existing, empty folder */
libname raw "&dm_lib";
options validvarname=v7 compress=yes;

%macro read_AKM_1(period);
%if %sysfunc(fileexist(&dm_csv/AKM&period..csv)) %then %do;
data raw.AKM&period;
  infile "&dm_csv/AKM&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 SOCIO13 8 NACE_DB07_13 8 BESKST13 $2;
  input PNR $ SOCIO13 NACE_DB07_13 BESKST13 $;
  label PNR='Personnummer' SOCIO13='Sociooekonomisk klassifikation version 2013'
    NACE_DB07_13='Branche for vaesentligste beskaeftigelse'
    BESKST13='Kode for personens vaesentligste indkomst-kilde (INDKOMST/AKM)';
run;
%end;
%else %put NOTE: AKM&period..csv is not in the folder, skipped.;
%mend;
%read_AKM_1(200812) %read_AKM_1(200912)

%macro read_AKM_2(period);
%if %sysfunc(fileexist(&dm_csv/AKM&period..csv)) %then %do;
data raw.AKM&period;
  infile "&dm_csv/AKM&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 SOCIO13 8 DISCO08_ALLE_INDK_13 $4 NACE_DB07_13 8 BESKST13 $2 DISCO08_LOEN_INDK $4;
  input PNR $ SOCIO13 DISCO08_ALLE_INDK_13 $ NACE_DB07_13 BESKST13 $ DISCO08_LOEN_INDK $;
  label PNR='Personnummer' SOCIO13='Sociooekonomisk klassifikation version 2013'
    DISCO08_ALLE_INDK_13='Fagkode for vaesentligste beskaeftigelse i aaret- fra 2010 (AKM)'
    NACE_DB07_13='Branche for vaesentligste beskaeftigelse'
    BESKST13='Kode for personens vaesentligste indkomst-kilde (INDKOMST/AKM)'
    DISCO08_LOEN_INDK='Fagkode for vaesentligste loenmodtagerbeskaeftigelse i aaret. (AKM)';
run;
%end;
%else %put NOTE: AKM&period..csv is not in the folder, skipped.;
%mend;
%read_AKM_2(201012) %read_AKM_2(201112) %read_AKM_2(201212) %read_AKM_2(201312) %read_AKM_2(201412) %read_AKM_2(201512)
    %read_AKM_2(201612) %read_AKM_2(201712) %read_AKM_2(201812) %read_AKM_2(201912) %read_AKM_2(202012)
    %read_AKM_2(202112) %read_AKM_2(202212) %read_AKM_2(202312) %read_AKM_2(202412) %read_AKM_2(202512)

%macro read_BEF_1(period);
%if %sysfunc(fileexist(&dm_csv/BEF&period..csv)) %then %do;
data raw.BEF&period;
  infile "&dm_csv/BEF&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 FOED_DAG 8 ALDER 8 KOEN 8 KOM $3 REG $2 BOP_VFRA 8 CIVST $1 CIV_VFRA 8 FAMILIE_ID 8 FAMILIE_TYPE 8
    PLADS 8 ANTPERSF 8 ANTBOERNF 8 MOR_ID $10 FAR_ID $10 AEGTE_ID $10 E_FAELLE_ID $10 IE_TYPE 8 OPR_LAND 8 FM_MARK 8
    HUSTYPE 8 ANTPERSH 8 ANTBOERNH 8 STATSB 8 FOEDREG_KODE $4;
  informat FOED_DAG BOP_VFRA CIV_VFRA yymmdd10.;
  format FOED_DAG BOP_VFRA CIV_VFRA yymmdd10.;
  input PNR $ FOED_DAG ALDER KOEN KOM $ REG $ BOP_VFRA CIVST $ CIV_VFRA FAMILIE_ID FAMILIE_TYPE PLADS ANTPERSF ANTBOERNF
    MOR_ID $ FAR_ID $ AEGTE_ID $ E_FAELLE_ID $ IE_TYPE OPR_LAND FM_MARK HUSTYPE ANTPERSH ANTBOERNH STATSB FOEDREG_KODE $;
  label PNR='Personnummer' FOED_DAG='Foedselsdato' ALDER='Alder paa referencetidspunktet' KOEN='Koen' KOM='Kommunekode'
    REG='Region' BOP_VFRA='Dato for tilflytning/indvandring' CIVST='Civilstand' CIV_VFRA='Civilstandsdato'
    FAMILIE_ID='Familiens identificerende nummer' FAMILIE_TYPE='Familietype' PLADS='Familiestatus'
    ANTPERSF='Antal personer i familien' ANTBOERNF='Antal boern i familien' MOR_ID='Moderens Person Id'
    FAR_ID='Faderens Person Id' AEGTE_ID='Aegtefaelle ID' E_FAELLE_ID='E_faelle'
    IE_TYPE='Indvandrere, efterkommere, personer med dansk oprindelse' OPR_LAND='Oprindelsesland'
    FM_MARK='Foraeldremarkering' HUSTYPE='Husstandstype' ANTPERSH='Antal personer i husstanden'
    ANTBOERNH='Antal boern i husstanden' STATSB='Statsborgerskab'
    FOEDREG_KODE='Kode for personens foedselsregistreringssted.';
run;
%end;
%else %put NOTE: BEF&period..csv is not in the folder, skipped.;
%mend;
%read_BEF_1(200712) %read_BEF_1(200812) %read_BEF_1(200912) %read_BEF_1(201012) %read_BEF_1(201112) %read_BEF_1(201212)
    %read_BEF_1(201312) %read_BEF_1(201412) %read_BEF_1(201512) %read_BEF_1(201612) %read_BEF_1(201712)
    %read_BEF_1(201812) %read_BEF_1(201912) %read_BEF_1(202012) %read_BEF_1(202112) %read_BEF_1(202212)
    %read_BEF_1(202312) %read_BEF_1(202412) %read_BEF_1(202512)

%macro read_BFL_1(period);
%if %sysfunc(fileexist(&dm_csv/BFL&period..csv)) %then %do;
data raw.BFL&period;
  infile "&dm_csv/BFL&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 AJO_ARBNR_SENR $10 AJO_CVR_NR_FRA_PROD_JOB $8 AJO_ARB_KOMKODE 8 AJO_BRANCHE07 8 AJO_JOB_START_DATO 8
    AJO_JOB_SLUT_DATO 8 AJO_SMALT_LOENBELOEB 8 AJO_BREDT_LOENBELOEB 8 AJO_LOENTIMER 8 AJO_INDBERETTEDE_LOENTIMER 8
    AJO_LOENTIME_KODE 8 AJO_FULDTID_BESKAEFTIGET 8 VMO_DISCO_KODE $6;
  informat AJO_JOB_START_DATO AJO_JOB_SLUT_DATO yymmdd10.;
  format AJO_JOB_START_DATO AJO_JOB_SLUT_DATO yymmdd10.;
  input PNR $ AJO_ARBNR_SENR $ AJO_CVR_NR_FRA_PROD_JOB $ AJO_ARB_KOMKODE AJO_BRANCHE07 AJO_JOB_START_DATO
    AJO_JOB_SLUT_DATO AJO_SMALT_LOENBELOEB AJO_BREDT_LOENBELOEB AJO_LOENTIMER AJO_INDBERETTEDE_LOENTIMER
    AJO_LOENTIME_KODE AJO_FULDTID_BESKAEFTIGET VMO_DISCO_KODE $;
  label PNR='Personnummer'
    AJO_ARBNR_SENR='10-cifret identifikationsnummer for et arbejdssted. Nummeret er ikke informationsbaerende. Nummeret er entydigt.'
    AJO_CVR_NR_FRA_PROD_JOB='Indberetterens CVR-nummer fra prodjob' AJO_ARB_KOMKODE='Arbejdsstedets kommunekode'
    AJO_BRANCHE07='DB07 branche knyttet til jobbets arbejdssted'
    AJO_JOB_START_DATO='Startdato for det komprimerede job.' AJO_JOB_SLUT_DATO='Slutdato for det komprimerede job.'
    AJO_SMALT_LOENBELOEB='Smalt loenbeloeb, som omfatter loenindkomst uden ATP-bidrag og personalegoder'
    AJO_BREDT_LOENBELOEB='Bredt loenbeloeb er en summering af al loenindkomst i eIR dvs. inkl. ATP-bidrag og personalegoder.'
    AJO_LOENTIMER='Loentimer paa komprimerede job.' AJO_INDBERETTEDE_LOENTIMER='Loentimer paa prodjob'
    AJO_LOENTIME_KODE='Kode for, om loentimer er indberettet eller imputeret'
    AJO_FULDTID_BESKAEFTIGET='Fuldtidsbeskaeftigelse' VMO_DISCO_KODE='DISCO kode';
run;
%end;
%else %put NOTE: BFL&period..csv is not in the folder, skipped.;
%mend;
%read_BFL_1(200812) %read_BFL_1(200912) %read_BFL_1(201012) %read_BFL_1(201112) %read_BFL_1(201212) %read_BFL_1(201312)
    %read_BFL_1(201412) %read_BFL_1(201512) %read_BFL_1(201612) %read_BFL_1(201712)

%macro read_BFL_2(period);
%if %sysfunc(fileexist(&dm_csv/BFL&period..csv)) %then %do;
data raw.BFL&period;
  infile "&dm_csv/BFL&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 AJO_ARBNR_SENR $10 AJO_CVR_NR_FRA_PROD_JOB $8 AJO_ARB_KOMKODE 8 AJO_BRANCHE07 8 AJO_JOB_START_DATO 8
    AJO_JOB_SLUT_DATO 8 AJO_SMALT_LOENBELOEB 8 AJO_BREDT_LOENBELOEB 8 AJO_LOENTIMER 8 AJO_INDBERETTEDE_LOENTIMER 8
    AJO_LOENTIME_KODE 8 AJO_FULDTID_BESKAEFTIGET 8 VMO_DISCO_KODE $6 ARBNR $10;
  informat AJO_JOB_START_DATO AJO_JOB_SLUT_DATO yymmdd10.;
  format AJO_JOB_START_DATO AJO_JOB_SLUT_DATO yymmdd10.;
  input PNR $ AJO_ARBNR_SENR $ AJO_CVR_NR_FRA_PROD_JOB $ AJO_ARB_KOMKODE AJO_BRANCHE07 AJO_JOB_START_DATO
    AJO_JOB_SLUT_DATO AJO_SMALT_LOENBELOEB AJO_BREDT_LOENBELOEB AJO_LOENTIMER AJO_INDBERETTEDE_LOENTIMER
    AJO_LOENTIME_KODE AJO_FULDTID_BESKAEFTIGET VMO_DISCO_KODE $ ARBNR $;
  label PNR='Personnummer'
    AJO_ARBNR_SENR='10-cifret identifikationsnummer for et arbejdssted. Nummeret er ikke informationsbaerende. Nummeret er entydigt.'
    AJO_CVR_NR_FRA_PROD_JOB='Indberetterens CVR-nummer fra prodjob' AJO_ARB_KOMKODE='Arbejdsstedets kommunekode'
    AJO_BRANCHE07='DB07 branche knyttet til jobbets arbejdssted'
    AJO_JOB_START_DATO='Startdato for det komprimerede job.' AJO_JOB_SLUT_DATO='Slutdato for det komprimerede job.'
    AJO_SMALT_LOENBELOEB='Smalt loenbeloeb, som omfatter loenindkomst uden ATP-bidrag og personalegoder'
    AJO_BREDT_LOENBELOEB='Bredt loenbeloeb er en summering af al loenindkomst i eIR dvs. inkl. ATP-bidrag og personalegoder.'
    AJO_LOENTIMER='Loentimer paa komprimerede job.' AJO_INDBERETTEDE_LOENTIMER='Loentimer paa prodjob'
    AJO_LOENTIME_KODE='Kode for, om loentimer er indberettet eller imputeret'
    AJO_FULDTID_BESKAEFTIGET='Fuldtidsbeskaeftigelse' VMO_DISCO_KODE='DISCO kode' ARBNR='Ingen label';
run;
%end;
%else %put NOTE: BFL&period..csv is not in the folder, skipped.;
%mend;
%read_BFL_2(201812) %read_BFL_2(201912) %read_BFL_2(202012) %read_BFL_2(202112) %read_BFL_2(202212) %read_BFL_2(202312)
    %read_BFL_2(202412) %read_BFL_2(202512)

%macro read_DOD_1(period);
%if %sysfunc(fileexist(&dm_csv/DOD&period..csv)) %then %do;
data raw.DOD&period;
  infile "&dm_csv/DOD&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 DODDATO 8;
  informat DODDATO yymmdd10.;
  format DODDATO yymmdd10.;
  input PNR $ DODDATO;
  label PNR='Personnummer' DODDATO='Dato for doedsfald';
run;
%end;
%else %put NOTE: DOD&period..csv is not in the folder, skipped.;
%mend;
%read_DOD_1(2025)

%macro read_DODSAASG_1(period);
%if %sysfunc(fileexist(&dm_csv/DODSAASG&period..csv)) %then %do;
data raw.DODSAASG&period;
  infile "&dm_csv/DODSAASG&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 D_DODSDATO 8 D_STATDATO 8 V_ALDER 8 C_BOPKOM $3 C_REGION $4 C_DODTILGRUNDL_ACME $4 C_DODSMAADE $1
    C_LISTEA $5 C_LISTEB $6;
  informat D_DODSDATO D_STATDATO yymmdd10.;
  format D_DODSDATO D_STATDATO yymmdd10.;
  input PNR $ D_DODSDATO D_STATDATO V_ALDER C_BOPKOM $ C_REGION $ C_DODTILGRUNDL_ACME $ C_DODSMAADE $ C_LISTEA $
    C_LISTEB $;
  label PNR='Personnummer' D_DODSDATO='D_DODSDATO' D_STATDATO='D_STATDATO' V_ALDER='V_ALDER' C_BOPKOM='C_BOPKOM'
    C_REGION='C_REGION' C_DODTILGRUNDL_ACME='Tilgrundliggende doedsaarsag ifoelge ACME' C_DODSMAADE='Doedsmaade'
    C_LISTEA='C_LISTEA' C_LISTEB='C_LISTEB';
run;
%end;
%else %put NOTE: DODSAASG&period..csv is not in the folder, skipped.;
%mend;
%read_DODSAASG_1(2022)

%macro read_FIRM_1(period);
%if %sysfunc(fileexist(&dm_csv/FIRM&period..csv)) %then %do;
data raw.FIRM&period;
  infile "&dm_csv/FIRM&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length CVRNR $8 GF_ANSATTE 8 GF_INKLEJER 8 GF_AARSV 8 GF_LGAGMV 8 GF_OMS 8 GF_AT 8 GF_AAT 8 GF_EGUL 8 GF_RFEP 8
    GF_AINV 8 GF_BRANCHE 8 GF_NACE_DB07 8 GF_GR019_DB07 $1 JUR_VIRK_FORM 8 JUR_BEL_KOM_KODE 8 JUR_BEL_REGION_KODE 8;
  input CVRNR $ GF_ANSATTE GF_INKLEJER GF_AARSV GF_LGAGMV GF_OMS GF_AT GF_AAT GF_EGUL GF_RFEP GF_AINV GF_BRANCHE
    GF_NACE_DB07 GF_GR019_DB07 $ JUR_VIRK_FORM JUR_BEL_KOM_KODE JUR_BEL_REGION_KODE;
  label CVRNR='CVR-nummer' GF_ANSATTE='Antal ansatte november' GF_INKLEJER='Antal beskaeftigede inkl. ejer'
    GF_AARSV='Antal ansatte (i aarsvaerk)' GF_LGAGMV='Loen, pension mv.' GF_OMS='Omsaetning'
    GF_AT='Aktiver i alt, ultimo' GF_AAT='Anlaegsaktiver i alt' GF_EGUL='Egenkapital'
    GF_RFEP='Resultat foer finansielle og ekstraordinaere poster' GF_AINV='Investeringer, netto'
    GF_BRANCHE='Ingen label' GF_NACE_DB07='4 cifret NACE (DB07)' GF_GR019_DB07='Hovedbranche, 19-Std.grp. (DB0'
    JUR_VIRK_FORM='Virksomhedsformen for JUR_enheden'
    JUR_BEL_KOM_KODE='Kommune_kode for JUR_enhed (beliggenhedsadresse)'
    JUR_BEL_REGION_KODE='Regions_kode for JUR_enhed (beliggenhedsadresse)';
run;
%end;
%else %put NOTE: FIRM&period..csv is not in the folder, skipped.;
%mend;
%read_FIRM_1(2008) %read_FIRM_1(2009) %read_FIRM_1(2010) %read_FIRM_1(2011) %read_FIRM_1(2012) %read_FIRM_1(2013)
    %read_FIRM_1(2014) %read_FIRM_1(2015) %read_FIRM_1(2016) %read_FIRM_1(2017) %read_FIRM_1(2018) %read_FIRM_1(2019)
    %read_FIRM_1(2020) %read_FIRM_1(2021) %read_FIRM_1(2022)

%macro read_FTBARN_1(period);
%if %sysfunc(fileexist(&dm_csv/FTBARN&period..csv)) %then %do;
data raw.FTBARN&period;
  infile "&dm_csv/FTBARN&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 FOED_DAG 8 KOEN 8 MOR1 $10 FAR1 $10;
  informat FOED_DAG yymmdd10.;
  format FOED_DAG yymmdd10.;
  input PNR $ FOED_DAG KOEN MOR1 $ FAR1 $;
  label PNR='Personnummer' FOED_DAG='Foedselsdato' KOEN='Koen' MOR1='Tidligste mor' FAR1='Tidligste far registreret';
run;
%end;
%else %put NOTE: FTBARN&period..csv is not in the folder, skipped.;
%mend;
%read_FTBARN_1(2025)

%macro read_IDAN_1(period);
%if %sysfunc(fileexist(&dm_csv/IDAN&period..csv)) %then %do;
data raw.IDAN&period;
  infile "&dm_csv/IDAN&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 ARBNR $10 CVRNR $8 LBNR $9 TYPE_2008 $1 ARB_HOVED_BRA_DB07 8 DISCO_KODE $4 SMALT_LOEN_BELOEB 8
    LOENTIMER 8 SMAL_TIMELOEN 8 ANSDAGE_2008 8 BREDT_LOEN_BELOEB 8 BRED_TIMELOEN 8 KOM 8 ANSAAR 8 ATP_BELOEB 8;
  input PNR $ ARBNR $ CVRNR $ LBNR $ TYPE_2008 $ ARB_HOVED_BRA_DB07 DISCO_KODE $ SMALT_LOEN_BELOEB LOENTIMER
    SMAL_TIMELOEN ANSDAGE_2008 BREDT_LOEN_BELOEB BRED_TIMELOEN KOM ANSAAR ATP_BELOEB;
  label PNR='Personnummer' ARBNR='Arbejdsgivernummer for virksomheden' CVRNR='CVR-nummer'
    LBNR='Arbejdsstedets loebenummer' TYPE_2008='Type for jobbet' ARB_HOVED_BRA_DB07='Arbejdsstedets branche'
    DISCO_KODE='Disco kode for loenmodtagere' SMALT_LOEN_BELOEB='Smalt loenbeloeb' LOENTIMER='Loentimer i jobbet'
    SMAL_TIMELOEN='Timeloen (smalt loenbeloeb)' ANSDAGE_2008='Antal dage i jobbet' BREDT_LOEN_BELOEB='Bredt loenbeloeb'
    BRED_TIMELOEN='Timeloen (bredt loenbeloeb)' KOM='Kommunekode' ANSAAR='Aar for ansaettelse paa arbejdssted'
    ATP_BELOEB='ATP-beloeb i aaret';
run;
%end;
%else %put NOTE: IDAN&period..csv is not in the folder, skipped.;
%mend;
%read_IDAN_1(2008) %read_IDAN_1(2009) %read_IDAN_1(2010) %read_IDAN_1(2011) %read_IDAN_1(2012) %read_IDAN_1(2013)
    %read_IDAN_1(2014) %read_IDAN_1(2015) %read_IDAN_1(2016) %read_IDAN_1(2017) %read_IDAN_1(2018) %read_IDAN_1(2019)
    %read_IDAN_1(2020) %read_IDAN_1(2021) %read_IDAN_1(2022) %read_IDAN_1(2023) %read_IDAN_1(2024)

%macro read_IDAP_1(period);
%if %sysfunc(fileexist(&dm_csv/IDAP&period..csv)) %then %do;
data raw.IDAP&period;
  infile "&dm_csv/IDAP&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 ARLEDGR_BRUTTO 8 ARLEDGR_NETTO 8 KON 8 ALDERNOV 8 SAMLET_SMALT_LOEN_BELOEB 8 PSOC_STATUS_KODE $3
    SSOC_STATUS_KODE 8 ERHVER 8 ERHVER79 8 ATPXX 8 LEDIGHED_BRUTTO 8 LEDIGHED_NETTO 8 SAMLET_BREDT_LOEN_BELOEB 8;
  input PNR $ ARLEDGR_BRUTTO ARLEDGR_NETTO KON ALDERNOV SAMLET_SMALT_LOEN_BELOEB PSOC_STATUS_KODE $ SSOC_STATUS_KODE
    ERHVER ERHVER79 ATPXX LEDIGHED_BRUTTO LEDIGHED_NETTO SAMLET_BREDT_LOEN_BELOEB;
  label PNR='Personnummer' ARLEDGR_BRUTTO='Aarsledighedsgrad (bruttoledighed)'
    ARLEDGR_NETTO='Aarsledighedsgrad (nettoledighed)' KON='Koen' ALDERNOV='Alder beregnet ultimo november'
    SAMLET_SMALT_LOEN_BELOEB='Samlet smal loen i aaret' PSOC_STATUS_KODE='Sociooekonomisk status i det primaere job'
    SSOC_STATUS_KODE='Sociooekonomisk status i det sekundaere job'
    ERHVER='Et skoen over den samlede erhvervserfaring fra 1980 (angivet i 1.000)'
    ERHVER79='Erhvervserfaring fra 1964 til ultimo 1979 opgjort ud fra ATP-indbetalinger. Opgjort i antal aar for personer foedt i 1921 - 1971.'
    ATPXX='ATP omregnet til B-sats' LEDIGHED_BRUTTO='Antal uger med bruttoledighed i aaret'
    LEDIGHED_NETTO='Antal uger med nettoledighed i aaret' SAMLET_BREDT_LOEN_BELOEB='Samlet bred loen i aaret';
run;
%end;
%else %put NOTE: IDAP&period..csv is not in the folder, skipped.;
%mend;
%read_IDAP_1(2008) %read_IDAP_1(2009) %read_IDAP_1(2010) %read_IDAP_1(2011) %read_IDAP_1(2012) %read_IDAP_1(2013)
    %read_IDAP_1(2014) %read_IDAP_1(2015) %read_IDAP_1(2016) %read_IDAP_1(2017) %read_IDAP_1(2018) %read_IDAP_1(2019)
    %read_IDAP_1(2020) %read_IDAP_1(2021) %read_IDAP_1(2022) %read_IDAP_1(2023) %read_IDAP_1(2024)

%macro read_IDAS_1(period);
%if %sysfunc(fileexist(&dm_csv/IDAS&period..csv)) %then %do;
data raw.IDAS&period;
  infile "&dm_csv/IDAS&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length LBNR $9 ARBNR $10 CVRNR $8 KOM 8 ARB_HOVED_BRA_DB07 8 ANTNOV 8 SMALT_LOEN_BELOEB 8 FILIAL 8 ENDNEDL 8;
  input LBNR $ ARBNR $ CVRNR $ KOM ARB_HOVED_BRA_DB07 ANTNOV SMALT_LOEN_BELOEB FILIAL ENDNEDL;
  label LBNR='Arbejdsstedets loebenummer' ARBNR='Arbejdsstedsnummer' CVRNR='CVR-nummer' KOM='Arbejdsstedets kommunekode'
    ARB_HOVED_BRA_DB07='Arbejdsstedets branche' ANTNOV='Antal ansatte pr. november' SMALT_LOEN_BELOEB='Smalt loenbeloeb'
    FILIAL='Antal arbejdssteder i firmaet (max. 9)' ENDNEDL='Endelig nedlaeggelse af arbejdssted';
run;
%end;
%else %put NOTE: IDAS&period..csv is not in the folder, skipped.;
%mend;
%read_IDAS_1(2008) %read_IDAS_1(2009) %read_IDAS_1(2010) %read_IDAS_1(2011) %read_IDAS_1(2012) %read_IDAS_1(2013)
    %read_IDAS_1(2014) %read_IDAS_1(2015) %read_IDAS_1(2016) %read_IDAS_1(2017) %read_IDAS_1(2018) %read_IDAS_1(2019)
    %read_IDAS_1(2020) %read_IDAS_1(2021) %read_IDAS_1(2022) %read_IDAS_1(2023)

%macro read_IEPE_1(period);
%if %sysfunc(fileexist(&dm_csv/IEPE&period..csv)) %then %do;
data raw.IEPE&period;
  infile "&dm_csv/IEPE&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 IE_TYPE 8 OPR_LAND 8;
  input PNR $ IE_TYPE OPR_LAND;
  label PNR='Personnummer' IE_TYPE='Indvandrere, efterkommere , personer med dansk oprindelse'
    OPR_LAND='Oprindelsesland';
run;
%end;
%else %put NOTE: IEPE&period..csv is not in the folder, skipped.;
%mend;
%read_IEPE_1(2025)

%macro read_IND_1(period);
%if %sysfunc(fileexist(&dm_csv/IND&period..csv)) %then %do;
data raw.IND&period;
  infile "&dm_csv/IND&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 LOENMV_13 8 NETOVSKUD_13 8 ERHVERVSINDK_13 8 OFF_OVERFORSEL_13 8 PRIVAT_PENSION_13 8
    FORMUEINDK_BRUTTO 8 PERINDKIALT_13 8 LEJEV_EGEN_BOLIG 8 RENTUDGPR 8 SKATMVIALT_13 8 DISPON_13 8 BANKAKT 8 KURSAKT 8
    OBLAKT 8 PANTAKT 8 KOEJD 8 EJENDOMSVURDERING 8 BANKGAELD 8 OBLGAELD 8 PANTGAELD 8 QAKTIVF_NY05 8 QPASSIVN 8
    FORMREST_NY05 8 LOENMV 8 NETOVSKUD 8 ERHVERVSINDK 8 FORMUEINDK_NY 8 DISPON_NY 8 PERSONINDK 8 INDESTPI 8 RESUINK_13 8
    BRUTTO 8 PERINDKIALT 8 ERHVERVSINDK_GL 8 NETOVSKUD_GL 8 OVERFORSINDK 8 QRENTUD2 8 DAGPENGE_KONTANT_13 8
    OFFPENS_EFTERLON_13 8 OVRIG_OVERFORSEL_13 8 QEFTLON 8 STIP 8 QPENSIALT 8 ANDOVERFORSEL 8 QPENSNY 8 EFTLOEN 8
    BESKST02 $2 ATPSAML 8 SLUTBID 8 FRADRAGBES 8 QRENTIND 8 AKTIEINDK 8 RENTEINDK 8 RENTUPRI 8 RUDGBANK 8 RENTUDIO 8
    QTILPENS 8 QTJPENS 8 QANDPENS 8 QPENSPRI 8 ARBLHUMV 8 ARBLHU 8 KONTHJ 8 ADAGP 8 BDAGP 8 LIGNFRDP 8 KAPINDKP 8
    PERINDKP 8 QSPLINDK 8;
  input PNR $ LOENMV_13 NETOVSKUD_13 ERHVERVSINDK_13 OFF_OVERFORSEL_13 PRIVAT_PENSION_13 FORMUEINDK_BRUTTO
    PERINDKIALT_13 LEJEV_EGEN_BOLIG RENTUDGPR SKATMVIALT_13 DISPON_13 BANKAKT KURSAKT OBLAKT PANTAKT KOEJD
    EJENDOMSVURDERING BANKGAELD OBLGAELD PANTGAELD QAKTIVF_NY05 QPASSIVN FORMREST_NY05 LOENMV NETOVSKUD ERHVERVSINDK
    FORMUEINDK_NY DISPON_NY PERSONINDK INDESTPI RESUINK_13 BRUTTO PERINDKIALT ERHVERVSINDK_GL NETOVSKUD_GL OVERFORSINDK
    QRENTUD2 DAGPENGE_KONTANT_13 OFFPENS_EFTERLON_13 OVRIG_OVERFORSEL_13 QEFTLON STIP QPENSIALT ANDOVERFORSEL QPENSNY
    EFTLOEN BESKST02 $ ATPSAML SLUTBID FRADRAGBES QRENTIND AKTIEINDK RENTEINDK RENTUPRI RUDGBANK RENTUDIO QTILPENS
    QTJPENS QANDPENS QPENSPRI ARBLHUMV ARBLHU KONTHJ ADAGP BDAGP LIGNFRDP KAPINDKP PERINDKP QSPLINDK;
  label PNR='Personnummer' LOENMV_13='Loenindkomst i alt' NETOVSKUD_13='Nettooverskud af selvstaendig virksomhed'
    ERHVERVSINDK_13='Erhvervsindkomst' OFF_OVERFORSEL_13='Offentlige overfoersler'
    PRIVAT_PENSION_13='Udbetalte private pensioner'
    FORMUEINDK_BRUTTO='Renteindtaegter og realiserede tab/gevinster paa vaerdipapirer'
    PERINDKIALT_13='Personindkomst i alt ekskl. beregnet lejevaerdi af egen bolig'
    LEJEV_EGEN_BOLIG='Beregnet lejevaerdi af egen bolig' RENTUDGPR='Fradragsberettigede renteudgifter'
    SKATMVIALT_13='Skat, arbejdsmarkedsbidrag og saerlig pension i alt'
    DISPON_13='Indkomst efter skat og renteudgifter tillagt beregnet lejevaerdi af egen bolig'
    BANKAKT='Indestaaende i pengeinstitut pr. 31. 12'
    KURSAKT='Kursvaerdi af danske aktier og investeringsforeningsbeviser i depot pr. 31. december'
    OBLAKT='Kursvaerdi af obligationer i depot (aktiver) pr. 31. 12'
    PANTAKT='Kursvaerdi af pantebreve i depot (aktiver) pr. 31. 12.'
    KOEJD='Kontant vaerdi af ejendomme i Danmark ejet pr. 31. 12'
    EJENDOMSVURDERING='Kontant ejendomsvaerdi af ejendomme i Danmark ejet pr. 31. 12'
    BANKGAELD='Gaeld til pengeinstitutter mv. pr. 31. 12' OBLGAELD='Kursvaerdi af obligationsgaeld pr. 31. 12'
    PANTGAELD='Pantebrevsgaeld pr. 31. 12' QAKTIVF_NY05='Aktiver ultimo aaret, ekskl. pensionsformuer'
    QPASSIVN='Passiver ultimo aaret' FORMREST_NY05='Nettorestformue ultimo aaret, ekskl. pensionsformuer'
    LOENMV='Loenindkomst i alt' NETOVSKUD='Nettooverskud af selvstaendig virksomhed inkl. visse honorarer'
    ERHVERVSINDK='Erhvervsindkomst, loen og nettooverskud af selvstaendig virksomhed'
    FORMUEINDK_NY='Samlede formueindkomster inkl. beregnet lejevaerdi af egen bolig'
    DISPON_NY='Indkomst efter skat og renter'
    PERSONINDK='Personindkomst i alt uden formueindkomst, og foer fradrag af arbejdsmarkedsbidrag og saerlig pensionsbidrag.'
    INDESTPI='Indestaaende i pengeinstitutter mv., kursvaerdi af obligationer og pantebreve i depot pr. 31. december'
    RESUINK_13='Restindkomst inkl. boernebidrag' BRUTTO='Skattepligtig bruttoindkomst foer fradrag'
    PERINDKIALT='Personindkomst i alt ekskl. beregnet lejevaerdi af egen bolig og foer fradrag af renteudgifter'
    ERHVERVSINDK_GL='Erhvervsindkomst, loen og nettooverskud af selvstaendig virksomhed'
    NETOVSKUD_GL='Nettooverskud af selvstaendig virksomhed foer kapitalindtaegter og udgifter'
    OVERFORSINDK='Samlede overfoerselsindkomster'
    QRENTUD2='Samlede fradragsberettigede renteudgifter inkl. virksomhedsrenter'
    DAGPENGE_KONTANT_13='Dagpenge og kontanthjaelp mv. ialt'
    OFFPENS_EFTERLON_13='foertids- og folkepenion, varmehjaelp, efterloen og fleksydelse.'
    OVRIG_OVERFORSEL_13='Andre overfoersler. SU, boligstoette, groen check og boernetilskud.'
    QEFTLON='Efterloen, overgangsydelse og(fra2008 flexydelse)' STIP='Stipendier fra Statens Uddannelsesstoette - SU'
    QPENSIALT='Alle pensionsindkomster' ANDOVERFORSEL='Andre overfoersler'
    QPENSNY='Folke- og foertidspension, delpension samt skattefrie tillaeg til foertidspensionister.'
    EFTLOEN='Efterloen ( fra 2009 ink.l fleksydelse)' BESKST02='Beskaeftigelsesstatus fra 2002 (Indkomst/AKM)'
    ATPSAML='Samlet ATP-bidrag i aaret' SLUTBID='Samlet arbejdsmarkedsbidrag' FRADRAGBES='Beskaeftigelsesfradrag'
    QRENTIND='Samlede skattepligtige renteindtaegter fra Danmark undtagen renteindtaegt i selvstaendig virksomhed'
    AKTIEINDK='Udbytte samt gevinst/tab paa aktier og visse aktiebaserede investeringsforeningsbeviser'
    RENTEINDK='Samlede skattepligtige renteindtaegter fra Danmark-fra 2010 ekskl. renteindtaegt af pantebreve uden for depot)'
    RENTUPRI='Renteudgift vedroerende prioritetsgaeld, ekskl. renteudgifter til udlandet, ekskl. renteudgifter i selvstaendig virksomhed'
    RUDGBANK='Renteudgifter til pengeinstitutter inkl. pantebreve i depot, (ekskl. renteudgifter til studielaan, boligstoettelaan, renteudgifter til udlandet og renteudgifter i selvstaendig virksomhed)'
    RENTUDIO='Oevrige rentudgifter, ekskl. lempelsesberettigede renteudgifter til udlandet og renteudgift i selvstaendig virksomhed'
    QTILPENS='Udbetalte pensioner fra ATP (ATP, saerlig og midlertidig pension)'
    QTJPENS='Tjenestemandspension inkl. pension til efterladte aegtefaeller og boern.'
    QANDPENS='Udbetalinger fra arbejdsmarkedspensioner( ekskl.tjenestemandspensioner) og private pensioner'
    QPENSPRI='Udbetalinger fra arbejdsmarkedspensioner(ekskl.tjenestemandspension) og private pensioner fra Danmark'
    ARBLHUMV='Arbejdsloeshedsdagpenge og uddannelsesgodtgoerelse' ARBLHU='Arbejdsloeshedsdagpenge'
    KONTHJ='Skattepligtig kontanthjaelp (underhold/forsoergelse)'
    ADAGP='Syge- og barselsdagpenge udbetalt af kommunerne ekskl. udbetaling til selvstaendige'
    BDAGP='Syge- og barselsdagpenge udbetalt af kommunerne til selvstaendige' LIGNFRDP='Ligningsmaessige fradrag'
    KAPINDKP='Skattemaessig kapitalindkomst beregnet af Skat'
    PERINDKP='Skattemaessig personlig indkomst beregnet af Skat' QSPLINDK='Skattepligtig indkomst';
run;
%end;
%else %put NOTE: IND&period..csv is not in the folder, skipped.;
%mend;
%read_IND_1(200812) %read_IND_1(200912) %read_IND_1(201012) %read_IND_1(201112) %read_IND_1(201212) %read_IND_1(201312)

%macro read_IND_2(period);
%if %sysfunc(fileexist(&dm_csv/IND&period..csv)) %then %do;
data raw.IND&period;
  infile "&dm_csv/IND&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 LOENMV_13 8 NETOVSKUD_13 8 ERHVERVSINDK_13 8 OFF_OVERFORSEL_13 8 PRIVAT_PENSION_13 8
    FORMUEINDK_BRUTTO 8 PERINDKIALT_13 8 LEJEV_EGEN_BOLIG 8 RENTUDGPR 8 SKATMVIALT_13 8 DISPON_13 8 BANKAKT 8 KURSAKT 8
    OBLAKT 8 PANTAKT 8 KOEJD 8 EJENDOMSVURDERING 8 BANKGAELD 8 OBLGAELD 8 PANTGAELD 8 QAKTIVF_NY05 8 QPASSIVN 8
    FORMREST_NY05 8 PERSONINDK 8 INDESTPI 8 RESUINK_13 8 DAGPENGE_KONTANT_13 8 OFFPENS_EFTERLON_13 8
    OVRIG_OVERFORSEL_13 8 QEFTLON 8 STIP 8 EFTLOEN 8 ATPSAML 8 SLUTBID 8 FRADRAGBES 8 QRENTIND 8 AKTIEINDK 8 RENTUPRI 8
    RUDGBANK 8 RENTUDIO 8 QTILPENS 8 QTJPENS 8 QANDPENS 8 QPENSPRI 8 ARBLHUMV 8 ARBLHU 8 KONTHJ 8 ADAGP 8 BDAGP 8
    LIGNFRDP 8 KAPINDKP 8 PERINDKP 8 QSPLINDK 8;
  input PNR $ LOENMV_13 NETOVSKUD_13 ERHVERVSINDK_13 OFF_OVERFORSEL_13 PRIVAT_PENSION_13 FORMUEINDK_BRUTTO
    PERINDKIALT_13 LEJEV_EGEN_BOLIG RENTUDGPR SKATMVIALT_13 DISPON_13 BANKAKT KURSAKT OBLAKT PANTAKT KOEJD
    EJENDOMSVURDERING BANKGAELD OBLGAELD PANTGAELD QAKTIVF_NY05 QPASSIVN FORMREST_NY05 PERSONINDK INDESTPI RESUINK_13
    DAGPENGE_KONTANT_13 OFFPENS_EFTERLON_13 OVRIG_OVERFORSEL_13 QEFTLON STIP EFTLOEN ATPSAML SLUTBID FRADRAGBES QRENTIND
    AKTIEINDK RENTUPRI RUDGBANK RENTUDIO QTILPENS QTJPENS QANDPENS QPENSPRI ARBLHUMV ARBLHU KONTHJ ADAGP BDAGP LIGNFRDP
    KAPINDKP PERINDKP QSPLINDK;
  label PNR='Personnummer' LOENMV_13='Loenindkomst i alt' NETOVSKUD_13='Nettooverskud af selvstaendig virksomhed'
    ERHVERVSINDK_13='Erhvervsindkomst' OFF_OVERFORSEL_13='Offentlige overfoersler'
    PRIVAT_PENSION_13='Udbetalte private pensioner'
    FORMUEINDK_BRUTTO='Renteindtaegter og realiserede tab/gevinster paa vaerdipapirer'
    PERINDKIALT_13='Personindkomst i alt ekskl. beregnet lejevaerdi af egen bolig'
    LEJEV_EGEN_BOLIG='Beregnet lejevaerdi af egen bolig' RENTUDGPR='Fradragsberettigede renteudgifter'
    SKATMVIALT_13='Skat, arbejdsmarkedsbidrag og saerlig pension i alt'
    DISPON_13='Indkomst efter skat og renteudgifter tillagt beregnet lejevaerdi af egen bolig'
    BANKAKT='Indestaaende i pengeinstitut pr. 31. 12'
    KURSAKT='Kursvaerdi af danske aktier og investeringsforeningsbeviser i depot pr. 31. december'
    OBLAKT='Kursvaerdi af obligationer i depot (aktiver) pr. 31. 12'
    PANTAKT='Kursvaerdi af pantebreve i depot (aktiver) pr. 31. 12.'
    KOEJD='Kontant vaerdi af ejendomme i Danmark ejet pr. 31. 12'
    EJENDOMSVURDERING='Kontant ejendomsvaerdi af ejendomme i Danmark ejet pr. 31. 12'
    BANKGAELD='Gaeld til pengeinstitutter mv. pr. 31. 12' OBLGAELD='Kursvaerdi af obligationsgaeld pr. 31. 12'
    PANTGAELD='Pantebrevsgaeld pr. 31. 12' QAKTIVF_NY05='Aktiver ultimo aaret, ekskl. pensionsformuer'
    QPASSIVN='Passiver ultimo aaret' FORMREST_NY05='Nettorestformue ultimo aaret, ekskl. pensionsformuer'
    PERSONINDK='Personindkomst i alt uden formueindkomst, og foer fradrag af arbejdsmarkedsbidrag og saerlig pensionsbidrag.'
    INDESTPI='Indestaaende i pengeinstitutter mv., kursvaerdi af obligationer og pantebreve i depot pr. 31. december'
    RESUINK_13='Restindkomst inkl. boernebidrag' DAGPENGE_KONTANT_13='Dagpenge og kontanthjaelp mv. ialt'
    OFFPENS_EFTERLON_13='foertids- og folkepenion, varmehjaelp, efterloen og fleksydelse.'
    OVRIG_OVERFORSEL_13='Andre overfoersler. SU, boligstoette, groen check og boernetilskud.'
    QEFTLON='Efterloen, overgangsydelse og(fra2008 flexydelse)' STIP='Stipendier fra Statens Uddannelsesstoette - SU'
    EFTLOEN='Efterloen ( fra 2009 ink.l fleksydelse)' ATPSAML='Samlet ATP-bidrag i aaret'
    SLUTBID='Samlet arbejdsmarkedsbidrag' FRADRAGBES='Beskaeftigelsesfradrag'
    QRENTIND='Samlede skattepligtige renteindtaegter fra Danmark undtagen renteindtaegt i selvstaendig virksomhed'
    AKTIEINDK='Udbytte samt gevinst/tab paa aktier og visse aktiebaserede investeringsforeningsbeviser'
    RENTUPRI='Renteudgift vedroerende prioritetsgaeld, ekskl. renteudgifter til udlandet, ekskl. renteudgifter i selvstaendig virksomhed'
    RUDGBANK='Renteudgifter til pengeinstitutter inkl. pantebreve i depot, (ekskl. renteudgifter til studielaan, boligstoettelaan, renteudgifter til udlandet og renteudgifter i selvstaendig virksomhed)'
    RENTUDIO='Oevrige rentudgifter, ekskl. lempelsesberettigede renteudgifter til udlandet og renteudgift i selvstaendig virksomhed'
    QTILPENS='Udbetalte pensioner fra ATP (ATP, saerlig og midlertidig pension)'
    QTJPENS='Tjenestemandspension inkl. pension til efterladte aegtefaeller og boern.'
    QANDPENS='Udbetalinger fra arbejdsmarkedspensioner( ekskl.tjenestemandspensioner) og private pensioner'
    QPENSPRI='Udbetalinger fra arbejdsmarkedspensioner(ekskl.tjenestemandspension) og private pensioner fra Danmark'
    ARBLHUMV='Arbejdsloeshedsdagpenge og uddannelsesgodtgoerelse' ARBLHU='Arbejdsloeshedsdagpenge'
    KONTHJ='Skattepligtig kontanthjaelp (underhold/forsoergelse)'
    ADAGP='Syge- og barselsdagpenge udbetalt af kommunerne ekskl. udbetaling til selvstaendige'
    BDAGP='Syge- og barselsdagpenge udbetalt af kommunerne til selvstaendige' LIGNFRDP='Ligningsmaessige fradrag'
    KAPINDKP='Skattemaessig kapitalindkomst beregnet af Skat'
    PERINDKP='Skattemaessig personlig indkomst beregnet af Skat' QSPLINDK='Skattepligtig indkomst';
run;
%end;
%else %put NOTE: IND&period..csv is not in the folder, skipped.;
%mend;
%read_IND_2(201412) %read_IND_2(201512) %read_IND_2(201612) %read_IND_2(201712) %read_IND_2(201812) %read_IND_2(201912)
    %read_IND_2(202012) %read_IND_2(202112) %read_IND_2(202212) %read_IND_2(202312) %read_IND_2(202412)
    %read_IND_2(202512)

%macro read_KRAF_1(period);
%if %sysfunc(fileexist(&dm_csv/KRAF&period..csv)) %then %do;
data raw.KRAF&period;
  infile "&dm_csv/KRAF&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 JOURNR $16 AFG_AFGOEDTO 8 AFG_GER7 8 AFG_AFGTYP3 8 AFG_AFGTYPKO 8 AFG_AFGALD 8 AFG_UBSTRFLG 8
    AFG_UBSTRFKO $1 AFG_BSTRFLGD 8 AFG_BSTRFKOD $1 AFG_BOEDEBLB 8 AFG_KONFSANT 8 AFG_STATUS 8;
  informat AFG_AFGOEDTO yymmdd10.;
  format AFG_AFGOEDTO yymmdd10.;
  input PNR $ JOURNR $ AFG_AFGOEDTO AFG_GER7 AFG_AFGTYP3 AFG_AFGTYPKO AFG_AFGALD AFG_UBSTRFLG AFG_UBSTRFKO $
    AFG_BSTRFLGD AFG_BSTRFKOD $ AFG_BOEDEBLB AFG_KONFSANT AFG_STATUS;
  label PNR='Personnummer' JOURNR='Politiets sagsnummer (Journalnummer)' AFG_AFGOEDTO='Afgoerelsens dato (RP)'
    AFG_GER7='Gerningskode syvcifret' AFG_AFGTYP3='Afgoerelsens eller sanktionens type (DS)'
    AFG_AFGTYPKO='Afgoerelsens el. sanktionens type (RP)' AFG_AFGALD='Alder paa afgoerelsestidspunktet (DS)'
    AFG_UBSTRFLG='Laengde af ubetinget frihedsstraf.' AFG_UBSTRFKO='Arten af ubetinget frihedsstraf.'
    AFG_BSTRFLGD='Laengde af betinget frihedsstraf' AFG_BSTRFKOD='Betinget strafkode'
    AFG_BOEDEBLB='Boedebeloebets stoerrelse' AFG_KONFSANT='Antal afsluttede bisigtelser (konfererede sager)'
    AFG_STATUS='Skal recorden anvendes til tabelleringen eller ikke.';
run;
%end;
%else %put NOTE: KRAF&period..csv is not in the folder, skipped.;
%mend;
%read_KRAF_1(200812) %read_KRAF_1(200912) %read_KRAF_1(201012) %read_KRAF_1(201112) %read_KRAF_1(201212)
    %read_KRAF_1(201312) %read_KRAF_1(201412) %read_KRAF_1(201512) %read_KRAF_1(201612) %read_KRAF_1(201712)
    %read_KRAF_1(201812) %read_KRAF_1(201912) %read_KRAF_1(202012) %read_KRAF_1(202112) %read_KRAF_1(202212)
    %read_KRAF_1(202312) %read_KRAF_1(202412) %read_KRAF_1(202512)

%macro read_KRAN_1(period);
%if %sysfunc(fileexist(&dm_csv/KRAN&period..csv)) %then %do;
data raw.KRAN&period;
  infile "&dm_csv/KRAN&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length JOURNR $16 ANM_GER7 8 ANM_KOMKOD 8 ANM_REGDATO 8 ANM_SIGTDATO 8 ANM_STARTDTO 8 ANM_SLUTDATO 8;
  informat ANM_REGDATO ANM_SIGTDATO ANM_STARTDTO ANM_SLUTDATO yymmdd10.;
  format ANM_REGDATO ANM_SIGTDATO ANM_STARTDTO ANM_SLUTDATO yymmdd10.;
  input JOURNR $ ANM_GER7 ANM_KOMKOD ANM_REGDATO ANM_SIGTDATO ANM_STARTDTO ANM_SLUTDATO;
  label JOURNR='Politiets sagsnummer (Journalnummer)' ANM_GER7='Gerningskode syvcifret, DS'
    ANM_KOMKOD='Gerningssted. Kommune-kode.' ANM_REGDATO='Registrerings-dato.' ANM_SIGTDATO='Sigtelses-dato'
    ANM_STARTDTO='GERNINGSSTARTDATO' ANM_SLUTDATO='GERNINGSSLUTDATO';
run;
%end;
%else %put NOTE: KRAN&period..csv is not in the folder, skipped.;
%mend;
%read_KRAN_1(200812) %read_KRAN_1(200912) %read_KRAN_1(201012) %read_KRAN_1(201112) %read_KRAN_1(201212)
    %read_KRAN_1(201312) %read_KRAN_1(201412) %read_KRAN_1(201512) %read_KRAN_1(201612) %read_KRAN_1(201712)
    %read_KRAN_1(201812) %read_KRAN_1(201912) %read_KRAN_1(202012) %read_KRAN_1(202112) %read_KRAN_1(202212)
    %read_KRAN_1(202312) %read_KRAN_1(202412) %read_KRAN_1(202512)

%macro read_KRKO_1(period);
%if %sysfunc(fileexist(&dm_csv/KRKO&period..csv)) %then %do;
data raw.KRKO&period;
  infile "&dm_csv/KRKO&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 JOURNR $16 KON_KONFJOUR $16 KON_GER7 8 KON_AFGTYPKO 8;
  input PNR $ JOURNR $ KON_KONFJOUR $ KON_GER7 KON_AFGTYPKO;
  label PNR='Personnummer' JOURNR='Politiets sagsnummer (Journalnummer)'
    KON_KONFJOUR='Politiets sagsnummer (journalnummer)' KON_GER7='Gerningskode syvcifret'
    KON_AFGTYPKO='Afgoerelsens el. sanktionens type (RP)';
run;
%end;
%else %put NOTE: KRKO&period..csv is not in the folder, skipped.;
%mend;
%read_KRKO_1(200812) %read_KRKO_1(200912) %read_KRKO_1(201012) %read_KRKO_1(201112) %read_KRKO_1(201212)
    %read_KRKO_1(201312) %read_KRKO_1(201412) %read_KRKO_1(201512) %read_KRKO_1(201612) %read_KRKO_1(201712)
    %read_KRKO_1(201812) %read_KRKO_1(201912) %read_KRKO_1(202012) %read_KRKO_1(202112) %read_KRKO_1(202212)
    %read_KRKO_1(202312) %read_KRKO_1(202412) %read_KRKO_1(202512)

%macro read_KRSI_1(period);
%if %sysfunc(fileexist(&dm_csv/KRSI&period..csv)) %then %do;
data raw.KRSI&period;
  infile "&dm_csv/KRSI&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 JOURNR $16 SIG_SIGTDTO 8 SIG_GER1DTO 8 SIG_GER2DTO 8 SIG_GER7 8 SIG_SIGTALD 8 SIG_KONFANT 8;
  informat SIG_SIGTDTO SIG_GER1DTO SIG_GER2DTO yymmdd10.;
  format SIG_SIGTDTO SIG_GER1DTO SIG_GER2DTO yymmdd10.;
  input PNR $ JOURNR $ SIG_SIGTDTO SIG_GER1DTO SIG_GER2DTO SIG_GER7 SIG_SIGTALD SIG_KONFANT;
  label PNR='Personnummer' JOURNR='Politiets sagsnummer (Journalnummer)' SIG_SIGTDTO='Sigtelsesdato'
    SIG_GER1DTO='Gerningsdag, startdato' SIG_GER2DTO='Gerningsdag, slutdato'
    SIG_GER7='Gerning el. lovovertraedelse til grund for sigtelsen(DS)' SIG_SIGTALD='Sigtelses-alder.'
    SIG_KONFANT='Antal afsluttede bisigtelser (konfererede sager)';
run;
%end;
%else %put NOTE: KRSI&period..csv is not in the folder, skipped.;
%mend;
%read_KRSI_1(200812) %read_KRSI_1(200912) %read_KRSI_1(201012) %read_KRSI_1(201112) %read_KRSI_1(201212)
    %read_KRSI_1(201312) %read_KRSI_1(201412) %read_KRSI_1(201512) %read_KRSI_1(201612) %read_KRSI_1(201712)
    %read_KRSI_1(201812) %read_KRSI_1(201912) %read_KRSI_1(202012) %read_KRSI_1(202112) %read_KRSI_1(202212)
    %read_KRSI_1(202312) %read_KRSI_1(202412) %read_KRSI_1(202512)

%macro read_LMDB_1(period);
%if %sysfunc(fileexist(&dm_csv/LMDB&period..csv)) %then %do;
data raw.LMDB&period;
  infile "&dm_csv/LMDB&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 EKSD 8 ATC $7 ATC1 $1 ATC2 $3 ATC3 $4 ATC4 $5 APK 8 KOM 8;
  informat EKSD yymmdd10.;
  format EKSD yymmdd10.;
  input PNR $ EKSD ATC $ ATC1 $ ATC2 $ ATC3 $ ATC4 $ APK KOM;
  label PNR='CPR-nummer' EKSD='Ekspeditionsdato' ATC='ATC-kode detaljeret (s)' ATC1='ATC-niveau 1 (s)'
    ATC2='ATC-niveau 2 (s)' ATC3='ATC-niveau 3 (s)' ATC4='ATC-niveau 4 (s)' APK='Antal pakninger' KOM='Kommunekode';
run;
%end;
%else %put NOTE: LMDB&period..csv is not in the folder, skipped.;
%mend;
%read_LMDB_1(200812) %read_LMDB_1(200912) %read_LMDB_1(201012) %read_LMDB_1(201112) %read_LMDB_1(201212)
    %read_LMDB_1(201312) %read_LMDB_1(201412) %read_LMDB_1(201512) %read_LMDB_1(201612) %read_LMDB_1(201712)
    %read_LMDB_1(201812) %read_LMDB_1(201912) %read_LMDB_1(202012) %read_LMDB_1(202112) %read_LMDB_1(202212)
    %read_LMDB_1(202312) %read_LMDB_1(202412) %read_LMDB_1(202512)

%macro read_PENSFORM_1(period);
%if %sysfunc(fileexist(&dm_csv/PENSFORM&period..csv)) %then %do;
data raw.PENSFORM&period;
  infile "&dm_csv/PENSFORM&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 INDKAAR 8 PF_KTRAKNR_DST $12 SSKTYPKOD $1 CPSSKATKOD $2 PENSDEPOTBLB 8 ANDAKKRGUBLB 8 ANDKOLBONUSBLB 8
    ANDSAEBONUSBLB 8 PF_BONUS_DST 8 PF_FORMUE 8 PF_FORMUEX 8;
  input PNR $ INDKAAR PF_KTRAKNR_DST $ SSKTYPKOD $ CPSSKATKOD $ PENSDEPOTBLB ANDAKKRGUBLB ANDKOLBONUSBLB ANDSAEBONUSBLB
    PF_BONUS_DST PF_FORMUE PF_FORMUEX;
  label PNR='Personnummer' INDKAAR='Indberetningsaar' PF_KTRAKNR_DST='PF_KTRAKNR_DST' SSKTYPKOD='Selskabstype'
    CPSSKATKOD='Skattekode' PENSDEPOTBLB='Pensionsdepot' ANDAKKRGUBLB='Andel i akkumuleret vaerdiregulering'
    ANDKOLBONUSBLB='Andel i kollektiv bonus' ANDSAEBONUSBLB='Andel i saerlig bonus'
    PF_BONUS_DST='DSTs fordeling af bonusser og hensaettelser paa ordninger' PF_FORMUE='Samlet pensionsformue foer skat'
    PF_FORMUEX='Samlet pensionsformue efter skat';
run;
%end;
%else %put NOTE: PENSFORM&period..csv is not in the folder, skipped.;
%mend;
%read_PENSFORM_1(2014) %read_PENSFORM_1(2015) %read_PENSFORM_1(2016) %read_PENSFORM_1(2017) %read_PENSFORM_1(2018)
    %read_PENSFORM_1(2019) %read_PENSFORM_1(2020) %read_PENSFORM_1(2021) %read_PENSFORM_1(2022) %read_PENSFORM_1(2023)
    %read_PENSFORM_1(2024) %read_PENSFORM_1(2025)

%macro read_RAS_1(period);
%if %sysfunc(fileexist(&dm_csv/RAS&period..csv)) %then %do;
data raw.RAS&period;
  infile "&dm_csv/RAS&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 PRIMAER_STATUS_KODE 8 SOC_STATUS_KODE 8 I_BEFOLKNINGEN_KODE 8 KOEN 8 ALDER_AMR 8 IE_TYPE 8 OPR_LAND 8
    BOPAEL_KOM_KODE 8 ARBNR $10 CVRNR $8 ARB_BEL_KOM_KODE 8 ARB_HOVED_BRA_DB07 8 DISCO_KODE $4 SMALT_LOENBELOEB 8
    LOENTIMER 8 BREDT_LOENBELOEB 8 HELTID_32_KODE 8;
  input PNR $ PRIMAER_STATUS_KODE SOC_STATUS_KODE I_BEFOLKNINGEN_KODE KOEN ALDER_AMR IE_TYPE OPR_LAND BOPAEL_KOM_KODE
    ARBNR $ CVRNR $ ARB_BEL_KOM_KODE ARB_HOVED_BRA_DB07 DISCO_KODE $ SMALT_LOENBELOEB LOENTIMER BREDT_LOENBELOEB
    HELTID_32_KODE;
  label PNR='Personnummer' PRIMAER_STATUS_KODE='Kode for primaer tilknytning til arbejdsmarkedet'
    SOC_STATUS_KODE='Sociooekonomisk status' I_BEFOLKNINGEN_KODE='I befolkningen paa referencetidspunktet' KOEN='Koen'
    ALDER_AMR='Alder ultimo maaneden' IE_TYPE='Indvandrere, efterkommere , personer med dansk oprindelse'
    OPR_LAND='Oprindelsesland' BOPAEL_KOM_KODE='Kommunekode for bopaelen' ARBNR='Arbejdsstedsnummer' CVRNR='CVR-nummer'
    ARB_BEL_KOM_KODE='Arbejdsstedskommune' ARB_HOVED_BRA_DB07='Branchekode' DISCO_KODE='Disco kode for loenmodtagere'
    SMALT_LOENBELOEB='Smalt loenbeloeb' LOENTIMER='LOENTIMER' BREDT_LOENBELOEB='Bredt loenbeloeb'
    HELTID_32_KODE='Heltid eller deltidsbeskaeftiget';
run;
%end;
%else %put NOTE: RAS&period..csv is not in the folder, skipped.;
%mend;
%read_RAS_1(200811) %read_RAS_1(200911) %read_RAS_1(201011) %read_RAS_1(201111) %read_RAS_1(201211) %read_RAS_1(201311)
    %read_RAS_1(201411) %read_RAS_1(201511) %read_RAS_1(201611) %read_RAS_1(201711) %read_RAS_1(201811)
    %read_RAS_1(201911) %read_RAS_1(202011) %read_RAS_1(202111) %read_RAS_1(202211) %read_RAS_1(202311)
    %read_RAS_1(202411)

%macro read_REAL_1(period);
%if %sysfunc(fileexist(&dm_csv/REAL&period..csv)) %then %do;
data raw.REAL&period;
  infile "&dm_csv/REAL&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 LAANNR $14 LAANDATO 8 EJENDOM $4 EJDKOM 8 EJDNR $7 HOVEDKNT 8 RESTOBL 8 RENTE 8 BIDRAG 8 RNTBIND 8
    RLOFT 8 RLOFTUDL 8 AFMULIG $3 AFSTART 8 AFSLUT 8 LOBETID 8 LTIDREST 8 TERMINER 8 LTV 8;
  informat LAANDATO yymmdd10.;
  format LAANDATO yymmdd10.;
  input PNR $ LAANNR $ LAANDATO EJENDOM $ EJDKOM EJDNR $ HOVEDKNT RESTOBL RENTE BIDRAG RNTBIND RLOFT RLOFTUDL AFMULIG $
    AFSTART AFSLUT LOBETID LTIDREST TERMINER LTV;
  label PNR='Personnummer' LAANNR='Ingen label' LAANDATO='Ingen label' EJENDOM='Ejendomstype' EJDKOM='Ingen label'
    EJDNR='Ingen label' HOVEDKNT='HOVEDKNT' RESTOBL='Finrest DKK' RENTE='Ingen label' BIDRAG='Beregnet bidrag DKK'
    RNTBIND='Ingen label' RLOFT='Ingen label' RLOFTUDL='Ingen label' AFMULIG='Ingen label' AFSTART='Ingen label'
    AFSLUT='Ingen label' LOBETID='Loebetid' LTIDREST='LTIDREST' TERMINER='TERMINER' LTV='LTV max indexed';
run;
%end;
%else %put NOTE: REAL&period..csv is not in the folder, skipped.;
%mend;
%read_REAL_1(2012) %read_REAL_1(2013) %read_REAL_1(2014) %read_REAL_1(2015) %read_REAL_1(2016) %read_REAL_1(2017)
    %read_REAL_1(2018) %read_REAL_1(2019) %read_REAL_1(2020) %read_REAL_1(2021) %read_REAL_1(2022) %read_REAL_1(2023)
    %read_REAL_1(2024) %read_REAL_1(2025)

%macro read_T_TUMOR_1(period);
%if %sysfunc(fileexist(&dm_csv/T_TUMOR&period..csv)) %then %do;
data raw.T_TUMOR&period;
  infile "&dm_csv/T_TUMOR&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length K_CPRNR $10 K_TUMORNR 8 D_DIAGNOSEDATO 8 C_ICD10 $5 C_TNM_T $6 C_TNM_N $6 C_TNM_M $6 C_MAKROGRUNDLAG $5
    C_MIKROGRUNDLAG $5 D_FDSDATO 8 V_DIAGNOSEALDER 8 C_KOMMUNE $3 C_STATUS $2 V_DIAGAAR $4 V_DIAGMD $2;
  informat D_DIAGNOSEDATO D_FDSDATO yymmdd10.;
  format D_DIAGNOSEDATO D_FDSDATO yymmdd10.;
  input K_CPRNR $ K_TUMORNR D_DIAGNOSEDATO C_ICD10 $ C_TNM_T $ C_TNM_N $ C_TNM_M $ C_MAKROGRUNDLAG $ C_MIKROGRUNDLAG $
    D_FDSDATO V_DIAGNOSEALDER C_KOMMUNE $ C_STATUS $ V_DIAGAAR $ V_DIAGMD $;
  label K_CPRNR='Personnummer' K_TUMORNR='Tumor loebenr'
    D_DIAGNOSEDATO='DiagnoseDato ( stemmer oprindelig fra diagnoseaar og diag.maaned )' C_ICD10='ICD10 koden'
    C_TNM_T='TNM klassifikation - T-akse' C_TNM_N='TNM klassifikation - N-akse' C_TNM_M='TNM klassifikation - M-akse'
    C_MAKROGRUNDLAG='Makroskopisk grundlag' C_MIKROGRUNDLAG='Mikroskopisk grundlag' D_FDSDATO='Foedselsdato'
    V_DIAGNOSEALDER='Alder paa diagnose tidspunkt.' C_KOMMUNE='Kommunekode'
    C_STATUS='90=doed,80=udrejst,70=forsvundet,blank=levende' V_DIAGAAR='Diagnoseaar' V_DIAGMD='Diagnosemaaned';
run;
%end;
%else %put NOTE: T_TUMOR&period..csv is not in the folder, skipped.;
%mend;
%read_T_TUMOR_1(2025)

%macro read_UDDA_1(period);
%if %sysfunc(fileexist(&dm_csv/UDDA&period..csv)) %then %do;
data raw.UDDA&period;
  infile "&dm_csv/UDDA&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 HFAUDD 8 HF_VFRA 8 HF_KILDE 8 UDD 8 IG_VFRA 8 IGINSTNR $6 ALMAUDD 8 ALM_VFRA 8 ERHAUDD 8 ERH_VFRA 8;
  informat HF_VFRA IG_VFRA ALM_VFRA ERH_VFRA yymmdd10.;
  format HF_VFRA IG_VFRA ALM_VFRA ERH_VFRA yymmdd10.;
  input PNR $ HFAUDD HF_VFRA HF_KILDE UDD IG_VFRA IGINSTNR $ ALMAUDD ALM_VFRA ERHAUDD ERH_VFRA;
  label PNR='Personnummer' HFAUDD='Hoejest fuldfoerte uddannelse'
    HF_VFRA='Tidspunkt for opnaaet hoejst fuldfoerte uddannelse' HF_KILDE='Kilde til uddannelsesoplysningen'
    UDD='Uddannelseskode' IG_VFRA='Paabegyndelsestidspunkt for igangvaerende uddannelse'
    IGINSTNR='Institutionsnummer, igangvaerende uddannelse' ALMAUDD='Hoejest fuldfoerte almen uddannelse'
    ALM_VFRA='Tidspunkt for opnaaet almenuddannelse' ERHAUDD='Hoejest fuldfoerte erhvervskompetencegivende uddannelse'
    ERH_VFRA='Tidspunkt for opnaaet erhvervskompetancegivende uddannelse';
run;
%end;
%else %put NOTE: UDDA&period..csv is not in the folder, skipped.;
%mend;
%read_UDDA_1(200809) %read_UDDA_1(200909) %read_UDDA_1(201009) %read_UDDA_1(201109) %read_UDDA_1(201209)
    %read_UDDA_1(201309) %read_UDDA_1(201409) %read_UDDA_1(201509) %read_UDDA_1(201609) %read_UDDA_1(201709)
    %read_UDDA_1(201809) %read_UDDA_1(201909) %read_UDDA_1(202009) %read_UDDA_1(202109) %read_UDDA_1(202209)
    %read_UDDA_1(202309) %read_UDDA_1(202409) %read_UDDA_1(202509)

%macro read_UDFK_1(period);
%if %sysfunc(fileexist(&dm_csv/UDFK&period..csv)) %then %do;
data raw.UDFK&period;
  infile "&dm_csv/UDFK&period..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length PNR $10 SKOLEAAR $9 KLTRIN $2 GRUNDSKOLEFAG $47 FAGDISCIPLIN $18 PROEVEFORM $21 GRUNDSKOLENIVEAU $4
    GRUNDSKOLEKARAKTER 8 OPR_KARAKTER 8 SKALA 8 KARAKTERAARSAG $3 PROEVEART $8 PRIVATISTER $1 KLASSETYPE $37 KLBETEGN $3
    INSTNR $6;
  input PNR $ SKOLEAAR $ KLTRIN $ GRUNDSKOLEFAG $ FAGDISCIPLIN $ PROEVEFORM $ GRUNDSKOLENIVEAU $ GRUNDSKOLEKARAKTER
    OPR_KARAKTER SKALA KARAKTERAARSAG $ PROEVEART $ PRIVATISTER $ KLASSETYPE $ KLBETEGN $ INSTNR $;
  label PNR='Personnummer' SKOLEAAR='Skoleaar' KLTRIN='Klassetrin' GRUNDSKOLEFAG='Grundskolefag'
    FAGDISCIPLIN='Fagdiciplin' PROEVEFORM='Proeveform' GRUNDSKOLENIVEAU='Niveauet for karakteren'
    GRUNDSKOLEKARAKTER='Grundskolekarakter' OPR_KARAKTER='Oprindelig karakter' SKALA='Karakterskala'
    KARAKTERAARSAG='Angiver aarsag for udeblivelse ved proeve' PROEVEART='Proeveart' PRIVATISTER='Privatist'
    KLASSETYPE='Klassetype' KLBETEGN='Klassebetegnelse' INSTNR='Institutionsnummer';
run;
%end;
%else %put NOTE: UDFK&period..csv is not in the folder, skipped.;
%mend;
%read_UDFK_1(202607)

/* Stacked views: nothing is stored twice. dm_stack(BEF, befv, befSourceYear) gives raw.befv with the year of each file.
   plus=1 for BEF where older code takes the year as 1 January. */
%macro dm_stack(reg, name, col=aar, plus=0);
%local list k ds;
proc sql noprint;
  select memname into :list separated by ' ' from dictionary.tables
  where libname='RAW' and memtype='DATA' and prxmatch("/^%upcase(&reg)\d{4}(\d{2})?\s*$/", memname) order by memname;
quit;
%if %superq(list)= %then %do; %put NOTE: no yearly file of &reg in RAW.; %return; %end;
data raw.&name / view=raw.&name;
  length dm_src $41 &col 8;
  set
  %let k=1; %let ds=%scan(&list,1,%str( ));
  %do %while(&ds ne ); raw.&ds %let k=%eval(&k+1); %let ds=%scan(&list,&k,%str( )); %end;
  indsname=dm_src;
  &col = input(substr(scan(dm_src,2,'.'), %length(&reg)+1, 4), 4.) + &plus;
run;
%mend;

%dm_stack(AKM, akmv)
%dm_stack(BEF, befv)
%dm_stack(BFL, bflv)
%dm_stack(FIRM, firmv)
%dm_stack(IDAN, idanv)
%dm_stack(IDAP, idapv)
%dm_stack(IDAS, idasv)
%dm_stack(IND, indv)
%dm_stack(KRAF, krafv)
%dm_stack(KRAN, kranv)
%dm_stack(KRKO, krkov)
%dm_stack(KRSI, krsiv)
%dm_stack(LMDB, lmdbv)
%dm_stack(PENSFORM, pensformv)
%dm_stack(RAS, rasv)
%dm_stack(REAL, realv)
%dm_stack(UDDA, uddav)
