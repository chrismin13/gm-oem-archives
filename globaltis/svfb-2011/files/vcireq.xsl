<?xml version="1.0"?>
<xsl:stylesheet version="1.0"
  	xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
<xsl:output method="html"/>

<xsl:template match="VCIReq">
	<xsl:apply-templates select="*[self::VCIReqBody]|*[self::VCIReqHeader]"/>		
</xsl:template>
	 
<xsl:template match="VCIReqHeader">
     <table width="90%" border="0" cellspacing="3">
		    <tr>
				<td>
					<xsl:apply-templates select="*[self::VCIReqType]"/>
				</td>		    
				<td>	
					<div align="right"><xsl:apply-templates select="*[self::Image]"/></div> 
				</td>
		  	</tr>
			
			<tr>
				<td>	
					<xsl:apply-templates select="*[self::VCIReqProcessing]|*[self::Settings]"/>
				</td>
			</tr>				
	</table>					
</xsl:template> 

<xsl:template match="VCIReqProcessing">
	<input type="hidden">
	<xsl:attribute name="name">
				<xsl:value-of select="@Name"/>
    </xsl:attribute>
   <xsl:attribute name="value">
				<xsl:value-of select="@EMail"/>
    </xsl:attribute>
 </input>
</xsl:template>

<xsl:template match="//VCIReqHeader/VCIReqType">
	<h2><xsl:apply-templates select="*[self::Label]"/></h2>
    		<input type="hidden">
			<xsl:attribute name="name">
				<xsl:value-of select="@Name"/>
    			</xsl:attribute>
   			<xsl:attribute name="value">
				<xsl:value-of select="@VCIReqTypeID"/>
    		</xsl:attribute>
 		</input>
	</xsl:template>

<xsl:template match="Settings">
   <table cellPadding="0" border="0" bgcolor="#d3d3d3">
	 <tr>
	  <td>
	  <xsl:apply-templates select="*[self::Label]"/>
      <xsl:apply-templates select="*[self::Group]"/>
		</td>
	 </tr>	
  </table> 
</xsl:template>

<xsl:template match="Group">
 <table cellPadding="0" border="0"> 
 <tr>
	 <td>
	   <xsl:apply-templates select="*[self::Setting]"/>
	 </td>	
 </tr>		
 </table>	
</xsl:template>
 

<xsl:template match="Setting">
 <xsl:if test="contains(current()/@ItemID,'ModuleVersion')">
    <xsl:text disable-output-escaping="yes">&lt;/td&gt;&lt;td&gt;&lt;table cellPadding=&quot;0&quot; border=&quot;0&quot; &gt;</xsl:text>
 </xsl:if>
 <xsl:if test="(contains(current()/@ItemID,'ModuleVersion') or contains(current()/@ItemID,'DatabaseVersion'))">
    <xsl:text disable-output-escaping="yes">&lt;tr&gt;&lt;td&gt;</xsl:text>
 </xsl:if>
 <xsl:if test="not(current()/@Value='')"> 
  <input type="text" readonly="readonly" style="background-color: #d3d3d3;">
	<xsl:attribute name="name">
			<xsl:value-of select="@ItemID"/>
    </xsl:attribute>
   <xsl:attribute name="value">
			<xsl:value-of select="@Value"/>
    </xsl:attribute>
    <xsl:attribute name="size">
    		<xsl:value-of select="string-length(@Value)" />    		
    </xsl:attribute>
 </input>
 </xsl:if>
 <xsl:if test="current()/@Value=''"> 
  <input type="hidden" readonly="readonly" style="background-color: #d3d3d3;">
	<xsl:attribute name="name">
			<xsl:value-of select="@ItemID"/>
    </xsl:attribute>
   <xsl:attribute name="value">
			<xsl:value-of select="@Value"/>
    </xsl:attribute>
    <xsl:attribute name="size">
    		<xsl:value-of select="string-length(@Value)" />    		
    </xsl:attribute>
 </input>
 </xsl:if>
 <xsl:if test="(contains(current()/@ItemID,'DatabaseVersion') or contains(current()/@ItemID,'ModuleVersion'))">
    <xsl:text disable-output-escaping="yes">&lt;/td&gt;&lt;/tr&gt;</xsl:text>
 </xsl:if> 
 <xsl:if test="contains(current()/@ItemID,'DatabaseVersion')">
    <xsl:text disable-output-escaping="yes">&lt;/table&gt;</xsl:text>
 </xsl:if>
</xsl:template>

<xsl:template match="VCIReqBody">	     
	  <xsl:if test="VCIReqGroup">
			<xsl:apply-templates select="*[self::VCIReqGroup]"/>		
	  </xsl:if>	
	  
      <xsl:if test="Label">
		<h3>
			<xsl:apply-templates select="*[self::Label]"/>
	 
		</h3> 
      </xsl:if>
      <xsl:if test="HTMLObject">
		<h4>
			<xsl:apply-templates select="*[self::HTMLObject]"/>
	 
		</h4> 
      </xsl:if>
      <xsl:if test="VCIReqElement">
	      <p>
		      <xsl:apply-templates select="*[self::VCIReqElement]"/>		
	      </p>
	  </xsl:if>	
</xsl:template>

<xsl:template match="//VCIReqBody/VCIReqElement">
		<xsl:if test="Label">						
	     	<xsl:apply-templates select="*[self::Label]"/>
		</xsl:if>	
		<xsl:if test="LabelElement">						
	     	<xsl:apply-templates select="*[self::LabelElement]"/>
		</xsl:if>	
		<xsl:if test="CheckBoxObject">	
  	  		<div align="center">
	     			<xsl:apply-templates select="*[self::CheckBoxObject]"/>
	    		</div>
		</xsl:if>
		<xsl:if test="RadioBoxObject">		
  	  		<div align="center">
	     			<xsl:apply-templates select="*[self::RadioBoxObject]"/>
	    		</div>
		</xsl:if>	
		<xsl:if test="Image">		
	     		<xsl:apply-templates select="*[self::Image]"/>
		</xsl:if>
		<xsl:if test="TextObject">		
	     		<xsl:apply-templates select="*[self::TextObject]"/>	    
		</xsl:if>
		<xsl:if test="TextAreaObject">		
	     		<xsl:apply-templates select="*[self::TextAreaObject]"/>	    
		</xsl:if>			
		<xsl:if test="SelectionObject">		
	     		<xsl:apply-templates select="*[self::SelectionObject]"/>	    
		</xsl:if>
</xsl:template> 

<xsl:template match="VCIReqGroup">
      <xsl:if test="VCIReqElement">
			<xsl:apply-templates select="*[self::VCIReqElement]"/>		
      </xsl:if>	 
      <xsl:if test="Label">
		<h3>
			<xsl:apply-templates select="*[self::Label]"/>
	 
		</h3> 
		
      </xsl:if>
      <xsl:if test="HTMLObject">
		<p>
			<xsl:apply-templates select="*[self::HTMLObject]"/>		
		</p> 
      </xsl:if>
	   	  
	<table width="100%" border="0" cellspacing="0" cellpadding="4">
   		<tr>				
			<xsl:apply-templates select="*[self::TableHeaderTag]"/>				
  		</tr>		 	
  	 	<xsl:apply-templates select="*[self::VCIReqElements]"/>			
  	</table>	
    <br />	
</xsl:template>

<xsl:template match="//VCIReqGroup/VCIReqElement">		
		<xsl:if test="Label">			
			<h3>
				<xsl:apply-templates select="*[self::Label]"/>
			</h3>
		</xsl:if>		
		
		<xsl:if test="LabelElement">						
	     	<xsl:apply-templates select="*[self::LabelElement]"/>
		</xsl:if>	
		<xsl:if test="CheckBoxObject">	
  	  		<div align="center">
	     			<xsl:apply-templates select="*[self::CheckBoxObject]"/>
	    		</div>
		</xsl:if>
		<xsl:if test="RadioBoxObject">		
  	  		<div align="center">
	     			<xsl:apply-templates select="*[self::RadioBoxObject]"/>
	    		</div>
		</xsl:if>	
		<xsl:if test="Image">		
	     		<xsl:apply-templates select="*[self::Image]"/>
		</xsl:if>
		<xsl:if test="TextObject">		
	     		<xsl:apply-templates select="*[self::TextObject]"/>	    
		</xsl:if>
		<xsl:if test="TextAreaObject">		
	     		<xsl:apply-templates select="*[self::TextAreaObject]"/>	    
		</xsl:if>			
		<xsl:if test="SelectionObject">		
	     		<xsl:apply-templates select="*[self::SelectionObject]"/>	    
		</xsl:if>
</xsl:template> 

<xsl:template match="//VCIReqGroup/VCIReqElements">
	<tr> 
		<xsl:if test="VCIReqElement">
			<xsl:apply-templates select="*[self::VCIReqElement]"/>				
		</xsl:if>			
	</tr> 
</xsl:template> 	
					
<xsl:template match="//VCIReqGroup/VCIReqElements/VCIReqElement">
	<td>
		<xsl:if test="@Width != ''">	
		<xsl:attribute name="width">
			<xsl:value-of select="@Width"/>
    	</xsl:attribute>		
		</xsl:if>
		<xsl:if test="Label">						
	     	<xsl:apply-templates select="*[self::Label]"/>
		</xsl:if>	
		<xsl:if test="LabelElement">						
	     	<xsl:apply-templates select="*[self::LabelElement]"/>
		</xsl:if>	
		<xsl:if test="CheckBoxObject">	
  	  		<div align="center">
	     			<xsl:apply-templates select="*[self::CheckBoxObject]"/>
	    		</div>
		</xsl:if>
		<xsl:if test="RadioBoxObject">		
  	  		<div align="center">
	     			<xsl:apply-templates select="*[self::RadioBoxObject]"/>
	    		</div>
		</xsl:if>	
		<xsl:if test="Image">		
	     		<xsl:apply-templates select="*[self::Image]"/>
		</xsl:if>
		<xsl:if test="TextObject">		
	     		<xsl:apply-templates select="*[self::TextObject]"/>	    
		</xsl:if>
		<xsl:if test="TextAreaObject">		
	     		<xsl:apply-templates select="*[self::TextAreaObject]"/>	    
		</xsl:if>	

		<xsl:if test="SelectionObject">		
	     		<xsl:apply-templates select="*[self::SelectionObject]"/>	    
		</xsl:if>
	</td>		
</xsl:template> 	

<xsl:template match="HTMLObject">
    <xsl:value-of select="comment()" disable-output-escaping="yes"/>
</xsl:template>

<xsl:template match="SelectionObject">
	<select>     	
     		<xsl:attribute name="name">
			<xsl:value-of select="@Name"/>
     		</xsl:attribute>	
		<option> </option>
		<xsl:for-each select="Option">
			<option>		    
		      		<xsl:attribute name="ID">
			     		<xsl:value-of select="@ID"/>
     	      			</xsl:attribute>	      
              			<xsl:if test="@ValueOptionSelected != ''">     	      
		   			<xsl:attribute name="selected">
				  		<xsl:value-of select="selected"/>
	        	  		</xsl:attribute>    
        	  		</xsl:if>      	      
		      		<xsl:for-each select="Label">
		         		<xsl:attribute name="xml">
			       			<xsl:value-of select="@Xml"/>
     	         			</xsl:attribute>
	   		       		<xsl:value-of select="@Label[1]"/>		   		       	  
     		  		</xsl:for-each>												   
			  </option>													
		</xsl:for-each>	 
	    
	</select>	
</xsl:template>	

<xsl:template match="TextObject">
	<input type="input">
		<xsl:attribute name="name">
			<xsl:value-of select="@Name"/>
     	</xsl:attribute>
		<xsl:if test="@Columns != ''"> 
			<xsl:attribute name="size">
				<xsl:value-of select="@Columns"/>
				</xsl:attribute>
		</xsl:if>  	
    	<xsl:if test="@ValueText != ''">     	 
			<xsl:attribute name="value">
				<xsl:value-of select="@ValueText"/>
			</xsl:attribute>	
    	</xsl:if>  
	</input>	 									
</xsl:template>

<xsl:template match="TextAreaObject">
	<textarea>
		<xsl:attribute name="name">
			<xsl:value-of select="@Name"/>
    		</xsl:attribute>
    		<xsl:attribute name="rows">
			<xsl:value-of select="@Rows"/>
    		</xsl:attribute>
    		<xsl:attribute name="cols">
			<xsl:value-of select="@Columns"/>
    		</xsl:attribute>
    		<xsl:if test="@ValueText != ''">     	      
			<xsl:value-of select="@ValueText"/>
    		</xsl:if>      	
   	</textarea>
</xsl:template>

<xsl:template match="CheckBoxObject">
	<input type="checkbox">
   		<xsl:attribute name="name">
			<xsl:value-of select="@Name"/>
     	</xsl:attribute>
   		<xsl:attribute name="id">
			<xsl:value-of select="@ID"/>
     	</xsl:attribute>
   		<xsl:attribute name="value">
			<xsl:value-of select="@Value"/>
     	</xsl:attribute>
     	<xsl:if test="@CheckedEnabled = 'on'">     	      
			<xsl:attribute name="checked">
				<xsl:value-of select="checked"/>
	    	</xsl:attribute>    
     	</xsl:if>      	  
    </input>
</xsl:template>

<xsl:template match="RadioBoxObject">
	<input type="radio">
    	<xsl:attribute name="name">
    		<xsl:value-of select="@Name"/>
     	</xsl:attribute>
   		<xsl:attribute name="id">
			<xsl:value-of select="@ID"/>
     	</xsl:attribute>
   		<xsl:attribute name="value">
			<xsl:value-of select="@Value"/>
     	</xsl:attribute>
     	<xsl:if test="@RadioEnabled = 'on'">     	      
			<xsl:attribute name="checked">
				<xsl:value-of select="checked"/>
	    	</xsl:attribute>    
     	</xsl:if>    
    </input>
</xsl:template> 


<xsl:template match="Label">
	<xsl:choose>
		<xsl:when test="@Bold='true'">
		<b>												
    		<xsl:value-of select="@Label"/>
       	</b> 
  		</xsl:when>
  		<xsl:otherwise>
   			<xsl:value-of select="@Label"/>
  		</xsl:otherwise>
	</xsl:choose>	
</xsl:template>

<xsl:template match="Image">
	<img>
		<xsl:attribute name="name">
			<xsl:value-of select="@Name"/>
    	</xsl:attribute>
    	<xsl:attribute name="src">
			<xsl:value-of select="@Source"/>
		</xsl:attribute>
		<xsl:if test="@Width != ''">	
			<xsl:attribute name="width">
				<xsl:value-of select="@Width"/>
			</xsl:attribute>			
		</xsl:if> 
		<xsl:if test="@Height != ''">	
			<xsl:attribute name="height">
				<xsl:value-of select="@Height"/>
			</xsl:attribute>
		</xsl:if> 
   	</img>
</xsl:template>


<xsl:template match="TableHeaderTag">
	<th>
		<xsl:if test="@Width != ''">	
		<xsl:attribute name="width">
			<xsl:value-of select="@Width"/>
    	</xsl:attribute>		
		</xsl:if>
	<xsl:apply-templates select="*[self::LabelElement]"/> 
	</th>

</xsl:template>


<xsl:template match="LabelElement">
	<label>
	<xsl:attribute name="for">
		    <xsl:value-of select="@ForAttr"/>		    	
    </xsl:attribute>
		<xsl:choose>
		<xsl:when test="@Align != ''">
		<div>													
			<xsl:attribute name="Align">
				<xsl:value-of select="@Align"/>		    	
			</xsl:attribute>
			<xsl:value-of select="@Label"/>
       	</div>	
  		</xsl:when>
  		<xsl:otherwise>
   			<xsl:value-of select="@Label"/>
  		</xsl:otherwise>
	</xsl:choose>
	</label>

</xsl:template>
</xsl:stylesheet>
