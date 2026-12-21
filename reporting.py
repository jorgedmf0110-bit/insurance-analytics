import xlsxwriter


def export(monthly,quality,results):
    with xlsxwriter.Workbook('reports/Scenario.xlsx') as book:
        s=book.add_worksheet('Scenario')
        m=book.add_worksheet('Monthly')
        navy='#12334A'
        title=book.add_format(dict(bold=True,bg_color=navy,font_color='white',valign='vcenter'))
        def fmt(pattern,inputs=False):
            return book.add_format(dict(num_format=pattern,font_color='#1261BD' if inputs else navy,
                bg_color='#DAEFFF' if inputs else '#F0F6F5'))
        count,rate,money=[fmt(p) for p in ['#,##0','0.00%','"€"#,##0.00']]
        for sheet in [s,m]:
            sheet.hide_gridlines(2)
            sheet.set_default_row(23)
            sheet.freeze_panes(3,1)
        m.set_column('A:I',16)
        m.write_row(0,0,monthly.columns.tolist(),title)
        m.freeze_panes(1,2)
        for i,row in enumerate(monthly.itertuples(index=False,name=None),1):
            for j,v in enumerate(row):
                if v==v:
                    m.write(i,j,v,[None,None,count,count,count,money,rate,rate,count][j])
        m.autofilter('A1:I25')
        s.set_column('A:A',32)
        s.set_column('B:E',20)
        s.merge_range('A1:E1','01    /    Insurance    •    Annual conversion scenario     |     Synthetic 2025',title)
        s.merge_range('A2:E2','Edit the blue cells. Enter 1% for a one percentage point increase. Volume and average price stay fixed.')
        s.write_row(3,0,['Channel','Quotes','Sales','Conversion','Average premium'],title)
        s.write_row(8,0,['Channel','Rate increase','New conversion','Extra policies','Extra premium'],title)
        for k,name in enumerate(['Phone','Web']):
            r,t=5+k,10+k
            a=monthly[monthly.channel==name].sum(numeric_only=True)
            s.write('A'+str(r),name)
            for col,src,val in [('B','C',a.quotes),('C','D',a.sales)]:
                s.write_formula(f'{col}{r}',f'=SUMIF(Monthly!B2:B25,A{r},Monthly!{src}2:{src}25)',count,val)
            s.write_formula(f'D{r}',f'=C{r}/B{r}',rate,a.sales/a.quotes)
            s.write_formula(f'E{r}',f'=SUMIF(Monthly!B2:B25,A{r},Monthly!F2:F25)/C{r}',money,a.written/a.sales)
            s.write(f'A{t}',name)
            inc=k*.01
            s.write(f'B{t}',inc,fmt('0.00%',True))
            s.write_formula(f'C{t}',f'=MAX(0,MIN(1,D{r}+B{t}))',rate,a.sales/a.quotes+inc)
            s.write_formula(f'D{t}',f'=ROUND(C{t}*B{r},0)-C{r}',count,round(a.quotes*inc))
            s.write_formula(f'E{t}',f'=D{t}*E{r}',money,round(a.quotes*inc)*a.written/a.sales)
        s.merge_range('A14:E14','02    /    Interpretation',title)
        s.merge_range('A15:E15','Extra written premium excludes claims, acquisition costs and cancellations. It is not profit.')
        s.merge_range('A16:E16','Monthly groups policies by quote month. Change is the movement in conversion from the previous month.')
